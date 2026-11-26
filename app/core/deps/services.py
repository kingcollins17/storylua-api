"""FastAPI dependencies for shared infrastructure services."""

from typing import Annotated

from fastapi import Depends

from app.core.services import ImageGenService, LLMService, StorageService


def get_image_gen_service() -> ImageGenService:
    """Return an ImageGenService bound to application settings."""
    return ImageGenService()


def get_storage_service() -> StorageService:
    """Return a StorageService bound to application settings."""
    return StorageService()


def get_llm_service() -> LLMService:
    """Return an LLMService bound to application settings."""
    return LLMService()


ImageGenDep = Annotated[ImageGenService, Depends(get_image_gen_service)]
StorageDep = Annotated[StorageService, Depends(get_storage_service)]
LLMDep = Annotated[LLMService, Depends(get_llm_service)]

__all__ = [
    "ImageGenDep",
    "LLMDep",
    "StorageDep",
    "get_image_gen_service",
    "get_llm_service",
    "get_storage_service",
]
