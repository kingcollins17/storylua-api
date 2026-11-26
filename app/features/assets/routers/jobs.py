"""REST endpoints for assets and AI jobs."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, HTTPException
from sqlmodel import select

from app.core.deps import ActorDep, SessionDep, get_owned_story
from app.core.models.asset import AIJob
from app.features.assets.schemas import AIJobRead

story_jobs_router = APIRouter(prefix="/stories/{story_id}/jobs", tags=["jobs"])


@story_jobs_router.get("", response_model=list[AIJobRead], summary="List jobs for a story")
async def api_list_story_jobs(
    story_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> list[AIJobRead]:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(
        select(AIJob)
        .where(AIJob.story_id == story_id)
        .order_by(AIJob.created_at.desc())  # type: ignore[union-attr]
    )
    return [AIJobRead.model_validate(j) for j in result.all()]


job_detail_router = APIRouter(prefix="/jobs/{job_id}", tags=["jobs"])


@job_detail_router.get("", response_model=AIJobRead, summary="Get a job by ID")
async def api_get_job(
    job_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> AIJobRead:
    job = await session.get(AIJob, job_id)
    if job is None or job.user_id != actor.owner_id:
        raise HTTPException(404, "Job not found")
    return AIJobRead.model_validate(job)

