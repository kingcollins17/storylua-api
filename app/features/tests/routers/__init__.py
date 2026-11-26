"""Tests feature routers."""

from fastapi import APIRouter

from app.features.tests.routers.tests import router as tests_router

router = APIRouter()
router.include_router(tests_router)

__all__ = ["router"]

