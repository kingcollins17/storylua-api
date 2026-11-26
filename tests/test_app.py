from uuid import UUID

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.core.security import (
    create_access_token,
    create_guest_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.core.deps import Actor, get_current_actor, require_actor
from app.main import app


def test_health_check() -> None:
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "storylua-api"


def test_openapi_routes_registered() -> None:
    with TestClient(app) as client:
        response = client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/health" in paths
    assert "/api/v1/auth/register" in paths
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/auth/guest" in paths
    assert "/api/v1/users/me" in paths


def test_password_hashing_roundtrip() -> None:
    hashed = hash_password("super-secret-password")
    assert hashed != "super-secret-password"
    assert verify_password("super-secret-password", hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_jwt_roundtrip() -> None:
    token = create_access_token(subject="user-123")
    payload = decode_access_token(token)
    assert payload["sub"] == "user-123"
    assert payload["token_type"] == "access"
    assert "exp" in payload
    assert "iat" in payload


def test_guest_token_endpoint_and_user_isolation() -> None:
    with TestClient(app) as client:
        guest_res = client.post("/api/v1/auth/guest")
        assert guest_res.status_code == 201
        data = guest_res.json()
        assert data["token_type"] == "bearer"
        guest_id = UUID(data["guest_id"])

        payload = decode_access_token(data["access_token"])
        assert payload["sub"] == str(guest_id)
        assert payload["token_type"] == "guest"

        # Guest tokens must be rejected by user-only endpoints.
        me_res = client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {data['access_token']}"},
        )
        assert me_res.status_code == 401


def test_actor_dependencies_with_guest_and_anonymous() -> None:
    probe_app = FastAPI()

    @probe_app.get("/optional")
    async def optional_route(actor: Actor = Depends(get_current_actor)) -> dict[str, object]:
        return {
            "is_authenticated": actor.is_authenticated,
            "is_guest": actor.is_guest,
            "owner_id": str(actor.owner_id) if actor.owner_id else None,
        }

    @probe_app.get("/required")
    async def required_route(actor: Actor = Depends(require_actor)) -> dict[str, str]:
        return {"owner_id": str(actor.owner_id)}

    guest_id, guest_token = create_guest_token()

    with TestClient(probe_app) as client:
        # Anonymous request succeeds on optional, fails on required.
        anon_opt = client.get("/optional")
        assert anon_opt.status_code == 200
        assert anon_opt.json() == {
            "is_authenticated": False,
            "is_guest": False,
            "owner_id": None,
        }
        assert client.get("/required").status_code == 401

        # Guest token resolves as a guest Actor on both routes.
        headers = {"Authorization": f"Bearer {guest_token}"}
        guest_opt = client.get("/optional", headers=headers)
        assert guest_opt.status_code == 200
        assert guest_opt.json() == {
            "is_authenticated": False,
            "is_guest": True,
            "owner_id": str(guest_id),
        }

        guest_req = client.get("/required", headers=headers)
        assert guest_req.status_code == 200
        assert guest_req.json() == {"owner_id": str(guest_id)}

        # Invalid token is rejected with 401 even on optional routes.
        bad_opt = client.get("/optional", headers={"Authorization": "Bearer invalid.token.here"})
        assert bad_opt.status_code == 401


def test_storylua_domain_routes_registered_and_protected() -> None:
    expected_paths = [
        "/api/v1/stories",
        "/api/v1/stories/{story_id}",
        "/api/v1/stories/{story_id}/discovery/start",
        "/api/v1/stories/{story_id}/discovery/respond",
        "/api/v1/stories/{story_id}/discovery",
        "/api/v1/stories/{story_id}/concept",
        "/api/v1/stories/{story_id}/concept/approve",
        "/api/v1/stories/{story_id}/decisions",
        "/api/v1/stories/{story_id}/characters",
        "/api/v1/characters/{character_id}",
        "/api/v1/characters/{character_id}/approve",
        "/api/v1/stories/{story_id}/world",
        "/api/v1/stories/{story_id}/world/locations",
        "/api/v1/locations/{location_id}",
        "/api/v1/stories/{story_id}/world/lore",
        "/api/v1/world-lore/{lore_id}",
        "/api/v1/stories/{story_id}/outline",
        "/api/v1/stories/{story_id}/chapters",
        "/api/v1/chapters/{chapter_id}",
        "/api/v1/chapters/{chapter_id}/scenes",
        "/api/v1/scenes/{scene_id}",
        "/api/v1/scenes/{scene_id}/approve",
        "/api/v1/scenes/{scene_id}/storyboard",
        "/api/v1/scenes/{scene_id}/storyboard/panels",
        "/api/v1/scenes/{scene_id}/panels",
        "/api/v1/panels/{panel_id}",
        "/api/v1/panels/{panel_id}/approve",
        "/api/v1/panels/{panel_id}/dialogue",
        "/api/v1/chapters/{chapter_id}/pages",
        "/api/v1/stories/{story_id}/exports",
        "/api/v1/exports/{export_id}",
        "/api/v1/stories/{story_id}/jobs",
        "/api/v1/jobs/{job_id}",
    ]
    with TestClient(app) as client:
        openapi_res = client.get("/openapi.json")
        assert openapi_res.status_code == 200
        paths = openapi_res.json()["paths"]
        for path in expected_paths:
            assert path in paths, f"Missing route: {path}"

        # Unauthenticated access to story endpoints must be rejected.
        assert client.get("/api/v1/stories").status_code == 401
        assert client.post("/api/v1/stories", json={"initial_idea": "A boy and his shadow"}).status_code == 401
