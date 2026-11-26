"""Cloudflare Workers AI image generation service."""

from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass

from cloudflare import AsyncCloudflare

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
        model_name = (model or self._settings.cloudflare_image_model).strip()

        try:
            async with AsyncCloudflare(api_token=api_token) as client:
                response = await client.ai.run(
                    model_name=model_name,
                    account_id=account_id,
                    prompt=cleaned_prompt,
                    steps=steps,
                )
        except Exception as exc:
            raise ImageGenError(f"Cloudflare image generation failed: {exc}") from exc

        image_bytes, content_type = self._extract_image_bytes(response)
        if not image_bytes:
            raise ImageGenError("Cloudflare returned an empty image payload.")

        return GeneratedImage(
            data=image_bytes,
            content_type=content_type,
            model=model_name,
        )

    @staticmethod
    def _extract_image_bytes(response: object) -> tuple[bytes, str]:
        """Extract raw image bytes from a Cloudflare AI response (base64 JSON or raw bytes)."""
        if isinstance(response, (bytes, bytearray)):
            return bytes(response), "image/png"

        image_b64: str | None = None
        if hasattr(response, "image"):
            image_b64 = getattr(response, "image")
        elif isinstance(response, dict):
            image_b64 = response.get("image")

        if not isinstance(image_b64, str) or not image_b64:
            raise ImageGenError("Unexpected response format from Cloudflare AI: missing 'image' field.")

        try:
            return base64.b64decode(image_b64, validate=True), "image/jpeg"
        except (binascii.Error, ValueError) as exc:
            raise ImageGenError("Cloudflare AI returned invalid base64 image data.") from exc

