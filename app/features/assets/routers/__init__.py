"""Assets and AI jobs feature routers."""

from fastapi import APIRouter

from app.features.assets.routers.jobs import (
    job_detail_router,
    story_jobs_router,
)

router = APIRouter()
router.include_router(story_jobs_router)
router.include_router(job_detail_router)

__all__ = ["router"]

