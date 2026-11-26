"""Unit tests for ImageGenService and StorageService."""

from __future__ import annotations

import asyncio
import base64
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from pydantic import BaseModel

from app.core.config import Settings
from app.core.services import (
    ImageGenError,
    ImageGenService,
    LLMError,
    LLMService,
    StorageError,
    StorageService,
)


def _cf_settings(**overrides: object) -> Settings:
    defaults = {
        "cloudflare_account_id": "acc-123",
        "cloudflare_api_token": "tok-456",
        "cloudflare_image_model": "@cf/black-forest-labs/flux-1-schnell",
        "r2_access_key_id": "r2-key",
        "r2_secret_access_key": "r2-secret",
        "r2_bucket_name": "storylua-test",
        "r2_public_base_url": "https://pub-test.r2.dev/",
    }
    defaults.update(overrides)
    return Settings(**defaults)  # type: ignore[arg-type]


def test_image_gen_validation_and_missing_creds() -> None:
    svc_no_creds = ImageGenService(_cf_settings(cloudflare_account_id="", cloudflare_api_token=""))
    with pytest.raises(ImageGenError, match="not configured"):
        asyncio.run(svc_no_creds.generate_image("a shadow boy"))

    svc = ImageGenService(_cf_settings())
    with pytest.raises(ValueError, match="Prompt must not be empty"):
        asyncio.run(svc.generate_image("   "))
    with pytest.raises(ValueError, match="steps must be between"):
        asyncio.run(svc.generate_image("a shadow boy", steps=9))


def test_image_gen_success_base64_and_bytes() -> None:
    raw_bytes = b"\xff\xd8\xff\xe0fake-jpeg"
    b64 = base64.b64encode(raw_bytes).decode()

    json_resp = MagicMock()
    json_resp.status_code = 200
    json_resp.headers = {"content-type": "application/json"}
    json_resp.json.return_value = {"success": True, "result": {"image": b64}}

    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)
    mock_client.post = AsyncMock(return_value=json_resp)

    svc = ImageGenService(_cf_settings())
    with patch("app.core.services.image_gen.httpx.AsyncClient", return_value=mock_client):
        result = asyncio.run(svc.generate_image("a cyberpunk lizard", steps=4))

    assert result.data == raw_bytes
    assert result.content_type == "image/jpeg"
    assert result.model == "@cf/black-forest-labs/flux-1-schnell"
    mock_client.post.assert_awaited_once_with(
        "https://api.cloudflare.com/client/v4/accounts/acc-123/ai/run/@cf/black-forest-labs/flux-1-schnell",
        headers={"Authorization": "Bearer tok-456"},
        json={"prompt": "a cyberpunk lizard", "steps": 4},
    )

    # Also verify raw bytes response (e.g. SDXL-Lightning)
    png_resp = MagicMock()
    png_resp.status_code = 200
    png_resp.headers = {"content-type": "image/png"}
    png_resp.content = b"\x89PNG\r\n\x1a\n"
    mock_client.post = AsyncMock(return_value=png_resp)
    with patch("app.core.services.image_gen.httpx.AsyncClient", return_value=mock_client):
        png_res = asyncio.run(svc.generate_image("a shadow", model="@cf/bytedance/stable-diffusion-xl-lightning"))
    assert png_res.data == b"\x89PNG\r\n\x1a\n"
    assert png_res.content_type == "image/png"


def test_storage_service_upload_and_presign() -> None:
    svc_no_creds = StorageService(_cf_settings(r2_access_key_id="", r2_bucket_name=""))
    with pytest.raises(StorageError, match="not configured"):
        asyncio.run(svc_no_creds.upload_bytes(b"abc", key="test/a.jpg"))

    mock_r2 = MagicMock()
    mock_r2.__aenter__ = AsyncMock(return_value=mock_r2)
    mock_r2.__aexit__ = AsyncMock(return_value=None)
    mock_r2.put_object = AsyncMock(return_value={})
    mock_r2.generate_presigned_url = AsyncMock(return_value="https://signed.example/a.jpg")
    mock_r2.delete_object = AsyncMock(return_value={})

    mock_session = MagicMock()
    mock_session.client.return_value = mock_r2

    svc = StorageService(_cf_settings())
    with patch("app.core.services.storage.aioboto3.Session", return_value=mock_session):
        uploaded = asyncio.run(
            svc.upload_generated_image(b"jpeg-bytes", prefix="panels/123", extension="jpg")
        )
        assert uploaded.bucket == "storylua-test"
        assert uploaded.key.startswith("panels/123/")
        assert uploaded.key.endswith(".jpg")
        assert uploaded.size_bytes == len(b"jpeg-bytes")
        assert uploaded.public_url == f"https://pub-test.r2.dev/{uploaded.key}"

        signed = asyncio.run(svc.get_presigned_url(uploaded.key, expires_in=600))
        assert signed == "https://signed.example/a.jpg"

        asyncio.run(svc.delete_object(uploaded.key))
        mock_r2.delete_object.assert_awaited_once_with(
            Bucket="storylua-test", Key=uploaded.key
        )


def test_llm_service_validation_and_generation() -> None:
    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

    class ConceptStub(BaseModel):
        title: str
        genre: list[str]

    svc_no_key = LLMService(_cf_settings(google_api_key=""))
    with pytest.raises(LLMError, match="not configured"):
        asyncio.run(svc_no_key.generate("Tell me a story", ConceptStub))

    svc = LLMService(_cf_settings(google_api_key="gem-key", gemini_model="gemini-3.5-flash-lite"))
    with pytest.raises(ValueError, match="Prompt must not be empty"):
        asyncio.run(svc.generate("   ", ConceptStub))
    with pytest.raises(ValueError, match="temperature must be between"):
        asyncio.run(svc.generate("Hello", ConceptStub, temperature=2.5))
    with pytest.raises(ValueError, match="Unsupported history message role"):
        asyncio.run(svc.generate("Hello", ConceptStub, history=[("alien", "hi")]))

    assert not hasattr(svc, "generate_text")

    mock_llm = MagicMock()
    structured_runnable = MagicMock()
    structured_runnable.ainvoke = AsyncMock(
        return_value=ConceptStub(title="The Shadow Within", genre=["dark fantasy"])
    )
    mock_llm.with_structured_output.return_value = structured_runnable

    history = [
        ("user", "I want a story about a boy whose shadow is alive."),
        {"role": "assistant", "content": "What genre are you imagining?"},
        HumanMessage(content="Dark fantasy"),
    ]

    with patch("app.core.services.llm.ChatGoogleGenerativeAI", return_value=mock_llm):
        concept = asyncio.run(
            svc.generate(
                "Generate the concept",
                ConceptStub,
                system_prompt="You are a story assistant.",
                history=history,
            )
        )
        assert concept.title == "The Shadow Within"
        assert concept.genre == ["dark fantasy"]

    sent_messages = structured_runnable.ainvoke.await_args.args[0]
    assert isinstance(sent_messages[0], SystemMessage)
    assert isinstance(sent_messages[1], HumanMessage)
    assert isinstance(sent_messages[2], AIMessage)
    assert isinstance(sent_messages[3], HumanMessage)
    assert isinstance(sent_messages[4], HumanMessage)
    assert sent_messages[4].content == "Generate the concept"

