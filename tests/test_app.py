from unittest.mock import AsyncMock, patch
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from app.core.database import get_session
from app.core.deps import (
    Actor,
    get_current_actor,
    get_image_gen_service,
    get_llm_service,
    get_storage_service,
    require_actor,
)
from app.core.models.asset import AIJob, Asset, PageAsset
from app.core.models.base import utc_now
from app.core.models.character import Character, CharacterReference, CharacterRelationship
from app.core.models.discovery import (
    ConversationMessage,
    StoryConcept,
    StoryConversation,
    StoryDecision,
)
from app.core.models.narrative import Chapter, Scene, StoryArc
from app.core.models.production import ComicPage, ComicPanel, PanelDialogue
from app.core.models.story import Story
from app.core.models.user import User
from app.core.models.world import World, WorldLocation, WorldLore
from app.core.security import (
    create_access_token,
    create_guest_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.main import app


def test_health_check() -> None:
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["detail"] == "Service is healthy"
    assert body["data"]["status"] == "ok"
    assert body["data"]["service"] == "storylua-api"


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
    assert "/api/v1/tests/image-gen" in paths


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
        body = guest_res.json()
        assert body["detail"] == "Guest session created"
        data = body["data"]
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
        "/api/v1/stories/{story_id}/chat",
        "/api/v1/stories/{story_id}/messages",
        "/api/v1/stories/{story_id}/characters/{character_id}/reference",
        "/api/v1/stories/{story_id}/scenes/{scene_id}/page/render",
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
        assert client.post(
            f"/api/v1/stories/{uuid4()}/chat",
            json={"message": "Make the hero a detective"},
        ).status_code == 401
        assert client.get(f"/api/v1/stories/{uuid4()}/messages").status_code == 401
        assert client.post(
            f"/api/v1/stories/{uuid4()}/characters/{uuid4()}/reference",
        ).status_code == 401
        assert client.post(
            f"/api/v1/stories/{uuid4()}/scenes/{uuid4()}/page/render",
        ).status_code == 401


def test_openapi_security_schemes_and_base_response_wrapping() -> None:
    with TestClient(app) as client:
        spec = client.get("/openapi.json").json()

    schemes = spec["components"]["securitySchemes"]
    assert "OAuth2PasswordBearer" in schemes
    assert "HTTPBearer" in schemes

    # Login must return TokenResponse directly (not wrapped in BaseResponse) for Swagger UI.
    login_schema = spec["paths"]["/api/v1/auth/login"]["post"]["responses"]["200"]["content"][
        "application/json"
    ]["schema"]
    assert login_schema["$ref"].endswith("/TokenResponse")

    # All other JSON 200/201 endpoints should be wrapped in BaseResponse.
    for path, methods in spec["paths"].items():
        for method, operation in methods.items():
            if path == "/api/v1/auth/login" and method == "post":
                continue
            for code in ("200", "201"):
                if code in operation.get("responses", {}):
                    schema = operation["responses"][code]["content"]["application/json"]["schema"]
                    ref = schema.get("$ref", "")
                    assert "BaseResponse" in ref, f"{method.upper()} {path} ({code}) not wrapped: {schema}"


def test_guest_first_register_update_and_login_flows() -> None:
    from app.core.models.credit import CreditLedger

    users_by_id: dict[UUID, User] = {}
    credit_entries: list[CreditLedger] = []

    class FakeResult:
        def __init__(self, items: list[User], scalar: int | None = None) -> None:
            self._items = items
            self._scalar = scalar

        def first(self) -> User | None:
            return self._items[0] if self._items else None

        def one(self) -> int:
            return self._scalar if self._scalar is not None else 0

    class FakeSession:
        def add(self, obj: User | CreditLedger) -> None:
            if getattr(obj, "created_at", None) is None:
                obj.created_at = utc_now()
            if getattr(obj, "updated_at", None) is None:
                obj.updated_at = utc_now()
            if isinstance(obj, CreditLedger):
                credit_entries.append(obj)
            else:
                users_by_id[obj.id] = obj

        async def commit(self) -> None:
            return None

        async def refresh(self, obj: User) -> None:
            return None

        async def get(self, model: type[User], key: UUID) -> User | None:
            return users_by_id.get(key)

        async def exec(self, stmt: object) -> FakeResult:
            col_desc = getattr(stmt, "column_descriptions", [{}])[0]
            if col_desc.get("entity") is CreditLedger:
                # Aggregate SUM(credit_ledger.amount) query
                uid_val = None
                for criterion in getattr(stmt, "_where_criteria", ()):
                    right = getattr(criterion, "right", None)
                    if right is not None and hasattr(right, "value"):
                        uid_val = right.value
                balance = sum(e.amount for e in credit_entries if e.user_id == uid_val)
                return FakeResult([], scalar=balance)
            # Extract email filter value from SQLAlchemy binary expression
            email_val = None
            for criterion in getattr(stmt, "_where_criteria", ()):
                right = getattr(criterion, "right", None)
                if right is not None and hasattr(right, "value"):
                    email_val = right.value
            matches = [u for u in users_by_id.values() if u.email == email_val]
            return FakeResult(matches)

    async def override_session():
        yield FakeSession()

    app.dependency_overrides[get_session] = override_session
    try:
        with TestClient(app) as client:
            # 1. Register without email or password (no body)
            reg_res = client.post("/api/v1/auth/register")
            assert reg_res.status_code == 201
            reg_body = reg_res.json()
            assert reg_body["detail"] == "User registered successfully"
            token = reg_body["data"]["access_token"]
            user_data = reg_body["data"]["user"]
            user_id = user_data["id"]
            assert user_data["email"] is None
            assert "is_active" not in user_data

            # 2. Authenticate via Bearer token on /users/me and /users/me/credits
            credit_entries.append(CreditLedger(user_id=UUID(user_id), amount=50, transaction_type="grant"))
            credit_entries.append(CreditLedger(user_id=UUID(user_id), amount=-12, transaction_type="spend"))
            headers = {"Authorization": f"Bearer {token}"}
            me_res = client.get("/api/v1/users/me", headers=headers)
            assert me_res.status_code == 200
            assert me_res.json()["data"]["id"] == user_id
            assert me_res.json()["data"]["credit_balance"] == 38

            credits_res = client.get("/api/v1/users/me/credits", headers=headers)
            assert credits_res.status_code == 200
            assert credits_res.json()["data"] == {"credit_balance": 38}

            # 3. Login with just user_id (empty password) returns unwrapped TokenResponse
            id_login_res = client.post(
                "/api/v1/auth/login",
                data={"username": user_id},
            )
            assert id_login_res.status_code == 200
            assert "access_token" in id_login_res.json()
            assert "data" not in id_login_res.json()

            # 4. Update email, full_name, and password later for account recovery
            patch_res = client.patch(
                "/api/v1/users/me",
                headers=headers,
                json={
                    "email": "guest@example.com",
                    "full_name": "Recovered Guest",
                    "password": "strong-password-123",
                },
            )
            assert patch_res.status_code == 200
            updated_user = patch_res.json()["data"]
            assert updated_user["email"] == "guest@example.com"
            assert updated_user["full_name"] == "Recovered Guest"

            # 5. Login with email + password returns unwrapped TokenResponse
            email_login_res = client.post(
                "/api/v1/auth/login",
                data={"username": "guest@example.com", "password": "strong-password-123"},
            )
            assert email_login_res.status_code == 200
            assert "access_token" in email_login_res.json()

            # 6. Wrong password is rejected
            bad_login_res = client.post(
                "/api/v1/auth/login",
                data={"username": "guest@example.com", "password": "wrong-password"},
            )
            assert bad_login_res.status_code == 401
    finally:
        app.dependency_overrides.pop(get_session, None)


def test_story_ai_chat_updates_db_and_returns_full_story() -> None:
    store: dict[type[object], list[object]] = {
        Story: [],
        StoryConcept: [],
        Character: [],
        CharacterReference: [],
        CharacterRelationship: [],
        Asset: [],
        PageAsset: [],
        AIJob: [],
        World: [],
        WorldLocation: [],
        WorldLore: [],
        StoryArc: [],
        Chapter: [],
        Scene: [],
        ComicPage: [],
        ComicPanel: [],
        PanelDialogue: [],
        StoryDecision: [],
        StoryConversation: [],
        ConversationMessage: [],
    }
    guest_id, guest_token = create_guest_token()
    story = Story(
        owner_id=guest_id,
        title="Untitled",
        initial_idea="A detective in a floating city",
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    store[Story].append(story)

    class FakeExecResult:
        def __init__(self, items: list[object], scalar: int | None = None) -> None:
            self._items = items
            self._scalar = scalar

        def first(self) -> object | None:
            return self._items[0] if self._items else None

        def all(self) -> list[object]:
            return list(self._items)

        def one(self) -> int:
            return self._scalar if self._scalar is not None else len(self._items)

    class FakeSession:
        def add(self, obj: object) -> None:
            if getattr(obj, "created_at", None) is None:
                setattr(obj, "created_at", utc_now())
            if getattr(obj, "updated_at", None) is None:
                setattr(obj, "updated_at", utc_now())
            bucket = store.setdefault(type(obj), [])
            if obj not in bucket:
                bucket.append(obj)

        async def flush(self) -> None:
            return None

        async def commit(self) -> None:
            return None

        async def refresh(self, obj: object) -> None:
            return None

        async def delete(self, obj: object) -> None:
            bucket = store.get(type(obj), [])
            if obj in bucket:
                bucket.remove(obj)

        async def get(self, model: type[object], key: UUID) -> object | None:
            for item in store.get(model, []):
                if getattr(item, "id", None) == key:
                    return item
            return None

        async def exec(self, stmt: object) -> FakeExecResult:
            col_desc = stmt.column_descriptions[0]  # type: ignore[attr-defined]
            entity = col_desc["entity"]
            is_count = entity is None
            if is_count:
                from_name = getattr(stmt.get_final_froms()[0], "name", "")  # type: ignore[attr-defined]
                entity = Story if from_name == "stories" else ConversationMessage
            items = list(store.get(entity, []))
            for criterion in getattr(stmt, "_where_criteria", ()):
                left = getattr(criterion, "left", None)
                right = getattr(criterion, "right", None)
                col_name = getattr(left, "key", None)
                val = getattr(right, "value", None)
                if col_name is not None and val is not None:
                    items = [i for i in items if getattr(i, col_name, None) == val]
            if is_count:
                return FakeExecResult([], scalar=len(items))
            offset_val = getattr(stmt, "_offset_clause", None)
            limit_val = getattr(stmt, "_limit_clause", None)
            offset = offset_val.value if offset_val is not None and hasattr(offset_val, "value") else 0
            limit = limit_val.value if limit_val is not None and hasattr(limit_val, "value") else None
            sliced = items[offset : offset + limit] if limit is not None else items[offset:]
            return FakeExecResult(sliced)

    class FakeBoundLLM:
        def __init__(self) -> None:
            self.calls = 0
            self.seen_system_prompts: list[str] = []

        async def ainvoke(self, messages: list[object]) -> AIMessage:
            self.calls += 1
            if self.calls == 1:
                self.seen_system_prompts.append(str(getattr(messages[0], "content", "")))
                assert "Compressed Story State:" in self.seen_system_prompts[0]
                assert "A detective in a floating city" in self.seen_system_prompts[0]
                assert "compressed_summary" in self.seen_system_prompts[0]
                return AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "id": "call_1",
                            "name": "update_story_details",
                            "args": {
                                "title": "Skyline Noir",
                                "genre": ["noir", "sci-fi"],
                                "compressed_summary": "Skyline Noir | noir,sci-fi | sky-detective mystery",
                            },
                        },
                        {
                            "id": "call_2",
                            "name": "upsert_character",
                            "args": {
                                "name": "Inspector Vance",
                                "role": "main character",
                                "short_description": "A cynical sky-detective.",
                            },
                        },
                        {
                            "id": "call_3",
                            "name": "update_world",
                            "args": {"name": "Aethelgard", "world_type": "floating-city"},
                        },
                        {
                            "id": "call_4",
                            "name": "upsert_page_panel",
                            "args": {
                                "chapter_number": 1,
                                "scene_number": 1,
                                "panel_number": 1,
                                "description": "Wide shot of Inspector Vance standing on a rain-slicked skybridge.",
                                "camera_angle": "low-angle",
                            },
                        },
                        {
                            "id": "call_5",
                            "name": "generate_character_reference",
                            "args": {
                                "character_name": "Inspector Vance",
                                "view_type": "portrait",
                            },
                        },
                    ],
                )
            return AIMessage(
                content=(
                    "I've titled your story Skyline Noir and added Inspector Vance in Aethelgard.\n"
                    '<suggested_actions>["Generate a reference portrait for Inspector Vance", '
                    '"Add a rival detective", "Render Chapter 1 Scene 1"]</suggested_actions>'
                )
            )

    class FakeLLMService:
        def bind_tools(self, tools: object, **kwargs: object) -> FakeBoundLLM:
            return FakeBoundLLM()

    async def override_session():
        yield FakeSession()

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_llm_service] = lambda: FakeLLMService()
    try:
        with (
            patch("app.features.stories.tools.run_character_reference_job", new=AsyncMock()),
            TestClient(app) as client,
        ):
            res = client.post(
                f"/api/v1/stories/{story.id}/chat",
                headers={"Authorization": f"Bearer {guest_token}"},
                json={"message": "Call it Skyline Noir, add protagonist Inspector Vance, and set it in Aethelgard", "mode": "advanced"},
            )
            assert res.status_code == 200
            body = res.json()
            assert body["detail"] == "AI response generated"
            data = body["data"]
            assert data["mode"] == "advanced"
            assert "Skyline Noir" in data["reply"]
            assert "<suggested_actions>" not in data["reply"]
            assert data["suggested_actions"] == [
                "Generate a reference portrait for Inspector Vance",
                "Add a rival detective",
                "Render Chapter 1 Scene 1",
            ]
            assert data["tool_calls_made"] == [
                "update_story_details",
                "upsert_character",
                "update_world",
                "upsert_page_panel",
                "generate_character_reference",
            ]
            assert len(data["jobs"]) == 1
            queued_job = data["jobs"][0]
            assert queued_job["job_type"] == "character_image"
            assert queued_job["status"] == "queued"

            # Poll AIJob status endpoint
            job_res = client.get(
                f"/api/v1/stories/{story.id}/jobs/{queued_job['job_id']}",
                headers={"Authorization": f"Bearer {guest_token}"},
            )
            assert job_res.status_code == 200
            job_data = job_res.json()["data"]
            assert job_data["id"] == queued_job["job_id"]
            assert job_data["job_type"] == "character_image"
            assert job_data["status"] == "queued"

            missing_job_res = client.get(
                f"/api/v1/stories/{story.id}/jobs/{uuid4()}",
                headers={"Authorization": f"Bearer {guest_token}"},
            )
            assert missing_job_res.status_code == 404
            assert story.compressed_summary == (
                f"id:{story.id} | Skyline Noir | noir,sci-fi | sky-detective mystery"
            )
            assert store[Character][0].compressed_summary is not None
            assert str(store[Character][0].id) in store[Character][0].compressed_summary
            assert store[ComicPanel][0].compressed_summary is not None
            assert str(store[ComicPanel][0].id) in store[ComicPanel][0].compressed_summary
            assert data["story"]["title"] == "Skyline Noir"
            assert data["story"]["genre"] == ["noir", "sci-fi"]
            assert len(data["story"]["characters"]) == 1
            assert data["story"]["characters"][0]["name"] == "Inspector Vance"
            assert data["story"]["characters"][0]["role"] == "protagonist"
            assert data["story"]["world"]["name"] == "Aethelgard"
            scene = data["story"]["chapters"][0]["scenes"][0]
            assert scene["page"]["page_number"] == 1
            assert "rendered_asset_id" in scene["page"]
            assert len(scene["page"]["panels"]) == 1
            panel = scene["page"]["panels"][0]
            assert "Wide shot of Inspector Vance" in panel["description"]
            assert "current_asset_id" not in panel
            assert "messages" not in data["story"]

            # Paginated conversation history endpoint
            page1 = client.get(
                f"/api/v1/stories/{story.id}/messages?page=1&per_page=1",
                headers={"Authorization": f"Bearer {guest_token}"},
            )
            assert page1.status_code == 200
            p1_data = page1.json()["data"]
            assert p1_data["page"] == 1
            assert p1_data["per_page"] == 1
            assert p1_data["total"] == 2
            assert p1_data["total_pages"] == 2
            assert len(p1_data["items"]) == 1
            assert p1_data["items"][0]["role"] == "user"

            page2 = client.get(
                f"/api/v1/stories/{story.id}/messages?page=2&per_page=1",
                headers={"Authorization": f"Bearer {guest_token}"},
            )
            assert page2.status_code == 200
            p2_data = page2.json()["data"]
            assert p2_data["page"] == 2
            assert len(p2_data["items"]) == 1
            assert p2_data["items"][0]["role"] == "assistant"

            # Direct character reference generation endpoint
            class FakeGeneratedImage:
                data = b"fake-png-bytes"
                content_type = "image/png"
                model = "@cf/black-forest-labs/flux-1-schnell"

            class FakeUploaded:
                key = "stories/test/char/ref.png"
                bucket = "storylua-assets"
                content_type = "image/png"
                size_bytes = 14
                public_url = "https://cdn.example.com/stories/test/char/ref.png"

            class FakeImageGenService:
                async def generate_image(self, prompt: str, *, steps: int = 4) -> FakeGeneratedImage:
                    assert "Inspector Vance" in prompt
                    return FakeGeneratedImage()

            deleted_keys: list[str] = []

            class FakeStorageService:
                async def upload_generated_image(self, data: bytes, **kwargs: object) -> FakeUploaded:
                    return FakeUploaded()

                async def download_bytes(self, key: str) -> bytes:
                    return b"fake-ref-png-bytes"

                async def delete_object(self, key: str) -> None:
                    deleted_keys.append(key)

            app.dependency_overrides[get_image_gen_service] = lambda: FakeImageGenService()
            app.dependency_overrides[get_storage_service] = lambda: FakeStorageService()

            char_id = data["story"]["characters"][0]["id"]
            ref_res = client.post(
                f"/api/v1/stories/{story.id}/characters/{char_id}/reference",
                headers={"Authorization": f"Bearer {guest_token}"},
                json={"view_type": "portrait"},
            )
            assert ref_res.status_code == 201
            ref_data = ref_res.json()["data"]
            assert ref_data["character_id"] == char_id
            assert ref_data["asset_url"] == "https://cdn.example.com/stories/test/char/ref.png"
            assert ref_data["is_canonical"] is True

            # Full story now includes the character's reference image
            story_res = client.get(
                f"/api/v1/stories/{story.id}",
                headers={"Authorization": f"Bearer {guest_token}"},
            )
            assert story_res.status_code == 200
            refs = story_res.json()["data"]["characters"][0]["references"]
            assert len(refs) == 1
            assert refs[0]["asset_url"] == "https://cdn.example.com/stories/test/char/ref.png"

            # Direct comic page render endpoint (uses page + all panels to generate 1 image)
            class FakePageImageGen:
                async def generate_image(
                    self,
                    prompt: str,
                    *,
                    steps: int = 4,
                    reference_images: list[bytes] | None = None,
                ) -> FakeGeneratedImage:
                    assert "Panel 1:" in prompt
                    assert "Inspector Vance" in prompt
                    assert "input_image_0 is Inspector Vance" in prompt
                    assert reference_images == [b"fake-ref-png-bytes"]
                    return FakeGeneratedImage()

            app.dependency_overrides[get_image_gen_service] = lambda: FakePageImageGen()
            scene_id = data["story"]["chapters"][0]["scenes"][0]["id"]
            render_res = client.post(
                f"/api/v1/stories/{story.id}/scenes/{scene_id}/page/render",
                headers={"Authorization": f"Bearer {guest_token}"},
                json={"steps": 4},
            )
            assert render_res.status_code == 201, render_res.text
            rendered_page = render_res.json()["data"]
            assert rendered_page["scene_id"] == scene_id
            assert rendered_page["rendered_asset_url"] == "https://cdn.example.com/stories/test/char/ref.png"
            assert rendered_page["status"] == "rendered"
            assert "Panel 1:" in rendered_page["generation_prompt"]
            assert len(store[PageAsset]) == 1

            # List stories with page/per_page pagination and genre included
            list_res = client.get(
                "/api/v1/stories?page=1&per_page=10",
                headers={"Authorization": f"Bearer {guest_token}"},
            )
            assert list_res.status_code == 200
            list_data = list_res.json()["data"]
            assert list_data["page"] == 1
            assert list_data["per_page"] == 10
            assert list_data["total"] == 1
            assert list_data["total_pages"] == 1
            assert len(list_data["items"]) == 1
            assert list_data["items"][0]["title"] == "Skyline Noir"
            assert list_data["items"][0]["genre"] == ["noir", "sci-fi"]

            # Delete scene -> cascades to ComicPage, ComicPanel, PageAsset, and Asset
            del_scene_res = client.delete(
                f"/api/v1/stories/{story.id}/scenes/{scene_id}",
                headers={"Authorization": f"Bearer {guest_token}"},
            )
            assert del_scene_res.status_code == 200
            assert del_scene_res.json()["detail"] == "Scene deleted"
            assert store[Scene] == []
            assert store[ComicPage] == []
            assert store[ComicPanel] == []
            assert store[PageAsset] == []
            assert len(store[Asset]) == 1  # only character reference asset remains
            assert len(deleted_keys) == 1

            # Delete character -> cascades to CharacterReference and Asset
            del_char_res = client.delete(
                f"/api/v1/stories/{story.id}/characters/{char_id}",
                headers={"Authorization": f"Bearer {guest_token}"},
            )
            assert del_char_res.status_code == 200
            assert del_char_res.json()["detail"] == "Character deleted"
            assert store[Character] == []
            assert store[CharacterReference] == []
            assert store[Asset] == []
            assert len(deleted_keys) == 2
    finally:
        app.dependency_overrides.pop(get_session, None)
        app.dependency_overrides.pop(get_llm_service, None)
        app.dependency_overrides.pop(get_image_gen_service, None)
        app.dependency_overrides.pop(get_storage_service, None)
