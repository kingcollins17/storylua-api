"""Shared FastAPI dependencies and ownership guards."""

from app.core.deps.auth import (
    Actor,
    ActorDep,
    CREDENTIALS_EXCEPTION,
    CurrentUserDep,
    bearer_scheme,
    get_current_actor,
    get_current_user,
    get_current_user_optional,
    oauth2_scheme,
    oauth2_scheme_optional,
    require_actor,
)
from app.core.deps.db import SessionDep, get_session
from app.core.deps.ownership import (
    get_owned_chapter,
    get_owned_character,
    get_owned_location,
    get_owned_lore,
    get_owned_panel,
    get_owned_scene,
    get_owned_story,
)
from app.core.deps.services import (
    ImageGenDep,
    LLMDep,
    StorageDep,
    get_image_gen_service,
    get_llm_service,
    get_storage_service,
)

__all__ = [
    "Actor",
    "ActorDep",
    "CREDENTIALS_EXCEPTION",
    "CurrentUserDep",
    "ImageGenDep",
    "LLMDep",
    "SessionDep",
    "StorageDep",
    "bearer_scheme",
    "get_current_actor",
    "get_current_user",
    "get_current_user_optional",
    "get_image_gen_service",
    "get_llm_service",
    "get_owned_chapter",
    "get_owned_character",
    "get_owned_location",
    "get_owned_lore",
    "get_owned_panel",
    "get_owned_scene",
    "get_owned_story",
    "get_session",
    "get_storage_service",
    "oauth2_scheme",
    "oauth2_scheme_optional",
    "require_actor",
]
