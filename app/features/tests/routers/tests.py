"""System testing and diagnostic endpoints.

Add or remove router functions here as needed when testing different parts of the system.
"""

from __future__ import annotations

import base64
import logging
import time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.core.deps import (
    Actor,
    ImageGenDep,
    SessionDep,
    StorageDep,
    get_current_actor,
)
from app.core.exceptions import raise_http_exception
from app.core.schemas import BaseResponse

logger = logging.getLogger("uvicorn.error")

router = APIRouter(prefix="/tests", tags=["tests"])


class ImageGenTestRequest(BaseModel):
    """Payload for testing the Cloudflare Workers AI image generation model."""

    prompt: str = Field(
        default="A comic book style portrait of a young detective in a neon-lit rainstorm",
        min_length=1,
        max_length=2000,
    )
    steps: int = Field(default=4, ge=1, le=8)
    model: str | None = Field(default=None, examples=[None])
    upload_to_r2: bool = False


@router.get("/ping", response_model=BaseResponse[dict[str, str]], summary="Basic test ping")
async def test_ping() -> BaseResponse[dict[str, str]]:
    """Verify the test router is reachable."""
    try:
        return BaseResponse(
            detail="Pong",
            data={"status": "ok", "feature": "tests"},
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)


@router.get("/db", response_model=BaseResponse[dict[str, str]], summary="Verify database connectivity")
async def test_db_connection(session: SessionDep) -> BaseResponse[dict[str, str]]:
    """Execute a lightweight query to verify PostgreSQL connectivity."""
    try:
        await session.exec(text("SELECT 1"))  # type: ignore[call-overload]
        return BaseResponse(
            detail="Database connected",
            data={"status": "ok", "database": "connected"},
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)


@router.get("/whoami", response_model=BaseResponse[dict[str, object]], summary="Inspect resolved request actor")
async def test_whoami(
    actor: Annotated[Actor, Depends(get_current_actor)],
) -> BaseResponse[dict[str, object]]:
    """Return the resolved actor (user, guest, or anonymous) for the current token."""
    try:
        return BaseResponse(
            detail="Actor resolved",
            data={
                "is_authenticated": actor.is_authenticated,
                "is_guest": actor.is_guest,
                "owner_id": str(actor.owner_id) if actor.owner_id else None,
                "email": actor.user.email if actor.user else None,
            },
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)


@router.post(
    "/image-gen",
    response_model=BaseResponse[dict[str, object]],
    summary="Test Cloudflare Workers AI image generation",
)
async def test_image_gen(
    payload: ImageGenTestRequest,
    image_gen: ImageGenDep,
    storage: StorageDep,
) -> BaseResponse[dict[str, object]]:
    """Generate a test image, log progress to the terminal, and optionally upload to R2."""
    try:
        logger.info(
            "[test_image_gen] Starting image generation | model=%s steps=%s upload_to_r2=%s prompt=%r",
            payload.model or "default",
            payload.steps,
            payload.upload_to_r2,
            payload.prompt,
        )
        t0 = time.perf_counter()
        generated = await image_gen.generate_image(
            payload.prompt,
            steps=payload.steps,
            model=payload.model,
        )
        elapsed = time.perf_counter() - t0
        logger.info(
            "[test_image_gen] Image generated in %.2fs | model=%s content_type=%s size_bytes=%d",
            elapsed,
            generated.model,
            generated.content_type,
            len(generated.data),
        )

        result: dict[str, object] = {
            "model": generated.model,
            "content_type": generated.content_type,
            "size_bytes": len(generated.data),
            "elapsed_seconds": round(elapsed, 2),
            "image_base64_preview": base64.b64encode(generated.data).decode("ascii")[:120] + "...",
        }

        if payload.upload_to_r2:
            logger.info("[test_image_gen] Uploading generated image to R2...")
            ext = "png" if "png" in generated.content_type else "jpg"
            uploaded = await storage.upload_generated_image(
                generated.data,
                prefix="tests",
                extension=ext,
                content_type=generated.content_type,
            )
            logger.info(
                "[test_image_gen] R2 upload complete | key=%s public_url=%s",
                uploaded.key,
                uploaded.public_url,
            )
            result["r2_key"] = uploaded.key
            result["r2_public_url"] = uploaded.public_url
            if uploaded.public_url is None:
                presigned_url = await storage.get_presigned_url(uploaded.key)
                logger.info("[test_image_gen] Generated presigned URL: %s", presigned_url)
                result["r2_presigned_url"] = presigned_url

        return BaseResponse(
            detail="Test image generated successfully",
            data=result,
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("[test_image_gen] Image generation test failed: %s", exc)
        raise_http_exception(exc)
