"""Cloudflare Workers AI image generation service."""

from __future__ import annotations

import base64
import binascii
import io
from collections.abc import Sequence
from dataclasses import dataclass

import httpx
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import Settings, get_settings


class ImageGenError(RuntimeError):
    """Raised when image generation fails or is misconfigured."""


@dataclass(frozen=True, slots=True)
class GeneratedImage:
    """In-memory representation of a generated image."""

    data: bytes
    content_type: str
    model: str


class ImageGenService:
    """Generates 512x512 images asynchronously via Cloudflare Workers AI."""

    MIN_STEPS = 1
    MAX_STEPS = 8
    OUTPUT_WIDTH = 512
    OUTPUT_HEIGHT = 512
    MAX_REFERENCE_IMAGES = 4
    _BASE_URL = "https://api.cloudflare.com/client/v4"

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    def _validate_config(self) -> tuple[str, str]:
        account_id = self._settings.cloudflare_account_id.strip()
        api_token = self._settings.cloudflare_api_token.strip()
        if not account_id or not api_token:
            raise ImageGenError(
                "Cloudflare credentials are not configured "
                "(CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN are required)."
            )
        return account_id, api_token

    @classmethod
    def _build_flux2_multipart(
        cls,
        prompt: str,
        *,
        steps: int,
        model_name: str,
        width: int,
        height: int,
        reference_images: Sequence[bytes] | None = None,
    ) -> dict[str, tuple[str | None, str | bytes, str] | tuple[None, str]]:
        """Build multipart/form-data fields for Cloudflare FLUX.2 models."""
        files: dict[str, tuple[str | None, str | bytes, str] | tuple[None, str]] = {
            "prompt": (None, prompt),
            "width": (None, str(width)),
            "height": (None, str(height)),
        }
        # Distilled Klein models use a fixed step count and reject custom steps.
        if "klein" not in model_name.lower():
            files["steps"] = (None, str(steps))

        if reference_images:
            for idx, img_bytes in enumerate(reference_images):
                if not img_bytes:
                    raise ValueError(f"reference_images[{idx}] must not be empty.")
                initial_mime = "image/png" if img_bytes.startswith(b"\x89PNG") else "image/jpeg"
                normalized_bytes, mime = cls._ensure_output_dimensions(img_bytes, initial_mime)
                ext = "png" if mime == "image/png" else "jpg"
                files[f"input_image_{idx}"] = (f"ref_{idx}.{ext}", normalized_bytes, mime)

        return files

    async def generate_image(
        self,
        prompt: str,
        *,
        steps: int = 4,
        model: str | None = None,
        reference_images: Sequence[bytes] | None = None,
    ) -> GeneratedImage:
        """Generate a 512x512 image from *prompt* using Cloudflare Workers AI.

        Args:
            prompt: Text description of the image to generate.
            steps: Number of diffusion steps (1-8; default 4).
            model: Optional model override (defaults to `settings.cloudflare_image_model`).
            reference_images: Optional sequence of up to 4 reference images (<= 512x512)
                for FLUX.2 multi-reference generation (`input_image_0`..`input_image_3`).

        Returns:
            GeneratedImage containing raw image bytes, MIME type, and model name.
        """
        cleaned_prompt = prompt.strip()
        if not cleaned_prompt:
            raise ValueError("Prompt must not be empty.")
        if not (self.MIN_STEPS <= steps <= self.MAX_STEPS):
            raise ValueError(f"steps must be between {self.MIN_STEPS} and {self.MAX_STEPS}.")
        if reference_images is not None and len(reference_images) > self.MAX_REFERENCE_IMAGES:
            raise ValueError(
                f"At most {self.MAX_REFERENCE_IMAGES} reference images are supported."
            )

        account_id, api_token = self._validate_config()
        raw_model = (model or "").strip().lstrip("/")
        if not raw_model or raw_model.lower() == "string":
            model_name = self._settings.cloudflare_image_model.strip().lstrip("/")
        elif not raw_model.startswith("@") and raw_model.lower().startswith("flux-2"):
            model_name = f"@cf/black-forest-labs/{raw_model}"
        else:
            model_name = raw_model
        url = f"{self._BASE_URL}/accounts/{account_id}/ai/run/{model_name}"
        headers = {"Authorization": f"Bearer {api_token}"}

        is_flux2 = "flux-2" in model_name.lower()
        if reference_images and not is_flux2:
            raise ValueError("reference_images are only supported with FLUX.2 models.")

        if is_flux2:
            files = self._build_flux2_multipart(
                cleaned_prompt,
                steps=steps,
                model_name=model_name,
                width=self.OUTPUT_WIDTH,
                height=self.OUTPUT_HEIGHT,
                reference_images=reference_images,
            )
            request_kwargs: dict[str, object] = {"files": files}
        else:
            payload: dict[str, object] = {"prompt": cleaned_prompt}
            if "flux" in model_name.lower():
                payload["steps"] = steps
            else:
                payload["num_steps"] = steps
                payload["width"] = self.OUTPUT_WIDTH
                payload["height"] = self.OUTPUT_HEIGHT
            request_kwargs = {"json": payload}

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(url, headers=headers, **request_kwargs)
        except httpx.HTTPError as exc:
            raise ImageGenError(f"Cloudflare image generation request failed: {exc}") from exc

        if response.status_code >= 400:
            raise ImageGenError(
                f"Cloudflare image generation failed for model '{model_name}' "
                f"(HTTP {response.status_code}): {response.text}"
            )

        image_bytes, content_type = self._extract_image_bytes(response)
        if not image_bytes:
            raise ImageGenError("Cloudflare returned an empty image payload.")

        image_bytes, content_type = self._ensure_output_dimensions(image_bytes, content_type)

        return GeneratedImage(
            data=image_bytes,
            content_type=content_type,
            model=model_name,
        )

    @classmethod
    def _ensure_output_dimensions(
        cls, image_bytes: bytes, content_type: str
    ) -> tuple[bytes, str]:
        """Ensure generated image is exactly 512x512, scaling squares or fitting non-squares."""
        target = (cls.OUTPUT_WIDTH, cls.OUTPUT_HEIGHT)
        try:
            with Image.open(io.BytesIO(image_bytes)) as img:
                if img.size == target:
                    return image_bytes, content_type

                if img.width == img.height:
                    resized = img.resize(target, Image.Resampling.LANCZOS)
                else:
                    resized = ImageOps.fit(img, target, method=Image.Resampling.LANCZOS)

                is_png = "png" in content_type.lower() or (img.format or "").upper() == "PNG"
                out_format = "PNG" if is_png else "JPEG"
                out_mime = "image/png" if is_png else "image/jpeg"

                if out_format == "JPEG" and resized.mode not in ("RGB", "L"):
                    resized = resized.convert("RGB")

                buf = io.BytesIO()
                save_kwargs = {"quality": 95} if out_format == "JPEG" else {}
                resized.save(buf, format=out_format, **save_kwargs)
                return buf.getvalue(), out_mime
        except UnidentifiedImageError as exc:
            raise ImageGenError("Cloudflare returned invalid image data.") from exc

    @staticmethod
    def _extract_image_bytes(response: httpx.Response) -> tuple[bytes, str]:
        """Extract raw image bytes from an HTTP response (base64 JSON or raw image bytes)."""
        resp_content_type = response.headers.get("content-type", "").lower()
        if resp_content_type.startswith("image/"):
            return response.content, resp_content_type.split(";")[0].strip()

        try:
            body = response.json()
        except ValueError:
            if response.content:
                return response.content, "image/png"
            raise ImageGenError("Cloudflare returned an unreadable image response.")

        image_b64: str | None = None
        if isinstance(body, dict):
            result = body.get("result")
            if isinstance(result, dict):
                image_b64 = result.get("image")
            elif isinstance(body.get("image"), str):
                image_b64 = body["image"]

        if not isinstance(image_b64, str) or not image_b64:
            raise ImageGenError("Cloudflare returned an unexpected image response format.")

        try:
            raw = base64.b64decode(image_b64, validate=True)
        except binascii.Error as exc:
            raise ImageGenError("Cloudflare returned invalid base64 image data.") from exc

        content_type = "image/png" if raw.startswith(b"\x89PNG") else "image/jpeg"
        return raw, content_type
