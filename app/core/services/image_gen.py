"""Cloudflare Workers AI image generation service."""

from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass

import httpx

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
    """Generates images asynchronously via Cloudflare Workers AI."""

    MIN_STEPS = 1
    MAX_STEPS = 8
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

    async def generate_image(
        self,
        prompt: str,
        *,
        steps: int = 4,
        model: str | None = None,
    ) -> GeneratedImage:
        """Generate an image from *prompt* using Cloudflare Workers AI.

        Args:
            prompt: Text description of the image to generate.
            steps: Number of diffusion steps (1-8; default 4).
            model: Optional model override (defaults to `settings.cloudflare_image_model`).

        Returns:
            GeneratedImage containing raw image bytes, MIME type, and model name.
        """
        cleaned_prompt = prompt.strip()
        if not cleaned_prompt:
            raise ValueError("Prompt must not be empty.")
        if not (self.MIN_STEPS <= steps <= self.MAX_STEPS):
            raise ValueError(f"steps must be between {self.MIN_STEPS} and {self.MAX_STEPS}.")

        account_id, api_token = self._validate_config()
        model_name = (model or self._settings.cloudflare_image_model).strip().lstrip("/")
        url = f"{self._BASE_URL}/accounts/{account_id}/ai/run/{model_name}"
        payload: dict[str, object] = {"prompt": cleaned_prompt}
        if "flux" in model_name.lower():
            payload["steps"] = steps
        else:
            payload["num_steps"] = steps

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    url,
                    headers={"Authorization": f"Bearer {api_token}"},
                    json=payload,
                )
        except httpx.HTTPError as exc:
            raise ImageGenError(f"Cloudflare image generation request failed: {exc}") from exc

        if response.status_code >= 400:
            raise ImageGenError(
                f"Cloudflare image generation failed (HTTP {response.status_code}): {response.text}"
            )

        image_bytes, content_type = self._extract_image_bytes(response)
        if not image_bytes:
            raise ImageGenError("Cloudflare returned an empty image payload.")

        return GeneratedImage(
            data=image_bytes,
            content_type=content_type,
            model=model_name,
        )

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
