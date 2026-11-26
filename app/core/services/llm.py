"""Google Gemini structured-output LLM service via LangChain."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, TypeVar

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel

from app.core.config import Settings, get_settings

T = TypeVar("T", bound=BaseModel)

HistoryItem = BaseMessage | tuple[str, str] | dict[str, Any]


class LLMError(RuntimeError):
    """Raised when LLM structured generation fails or is misconfigured."""


class LLMService:
    """Async structured-output and tool-calling service backed by Google Gemini."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    def _validate_config(self) -> str:
        api_key = self._settings.google_api_key.strip()
        if not api_key:
            raise LLMError(
                "Google Gemini API key is not configured "
                "(GOOGLE_API_KEY is required)."
            )
        return api_key

    def _build_chat_model(
        self,
        *,
        model: str | None = None,
        temperature: float = 0.7,
    ) -> ChatGoogleGenerativeAI:
        if not (0.0 <= temperature <= 2.0):
            raise ValueError("temperature must be between 0.0 and 2.0.")
        api_key = self._validate_config()
        model_name = (model or self._settings.gemini_model).strip()
        if not model_name:
            raise LLMError("Gemini model name is not configured (GEMINI_MODEL is required).")
        return ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=api_key,
            temperature=temperature,
        )

    @staticmethod
    def _coerce_history_message(item: HistoryItem) -> BaseMessage:
        """Convert a history entry into a LangChain BaseMessage."""
        if isinstance(item, BaseMessage):
            return item

        if isinstance(item, tuple) and len(item) == 2:
            role, content = item
        elif isinstance(item, dict) and "role" in item and "content" in item:
            role, content = item["role"], item["content"]
        else:
            raise ValueError(
                "History items must be a LangChain BaseMessage, (role, content) tuple, "
                "or {'role': ..., 'content': ...} dict."
            )

        role_key = str(getattr(role, "value", role)).strip().lower()
        text = str(content).strip()
        if not text:
            raise ValueError("History message content must not be empty.")

        if role_key in {"user", "human"}:
            return HumanMessage(content=text)
        if role_key in {"assistant", "ai", "model"}:
            return AIMessage(content=text)
        if role_key == "system":
            return SystemMessage(content=text)
        raise ValueError(f"Unsupported history message role: {role!r}")

    @classmethod
    def _build_messages(
        cls,
        prompt: str,
        *,
        system_prompt: str | None = None,
        history: Sequence[HistoryItem] | None = None,
    ) -> list[BaseMessage]:
        cleaned_prompt = prompt.strip()
        if not cleaned_prompt:
            raise ValueError("Prompt must not be empty.")

        messages: list[BaseMessage] = []
        if system_prompt and system_prompt.strip():
            messages.append(SystemMessage(content=system_prompt.strip()))
        if history:
            messages.extend(cls._coerce_history_message(item) for item in history)
        messages.append(HumanMessage(content=cleaned_prompt))
        return messages

    async def generate(
        self,
        prompt: str,
        response_schema: type[T],
        *,
        system_prompt: str | None = None,
        history: Sequence[HistoryItem] | None = None,
        model: str | None = None,
        temperature: float = 0.7,
    ) -> T:
        """Generate a validated Pydantic model instance matching *response_schema*.

        Args:
            prompt: Current user prompt.
            response_schema: Pydantic BaseModel class defining the structured output.
            system_prompt: Optional system instruction prepended to the conversation.
            history: Optional prior messages as LangChain `BaseMessage`s, `(role, content)`
                tuples, or `{"role": ..., "content": ...}` dicts.
            model: Optional Gemini model override.
            temperature: Sampling temperature between 0.0 and 2.0.
        """
        messages = self._build_messages(
            prompt,
            system_prompt=system_prompt,
            history=history,
        )
        llm = self._build_chat_model(model=model, temperature=temperature)
        structured_llm = llm.with_structured_output(response_schema)

        try:
            result = await structured_llm.ainvoke(messages)
        except Exception as exc:
            raise LLMError(f"Gemini structured generation failed: {exc}") from exc

        if isinstance(result, response_schema):
            return result
        if isinstance(result, dict):
            return response_schema.model_validate(result)
        raise LLMError("Gemini returned an unexpected structured output format.")

    def bind_tools(
        self,
        tools: Sequence[Any],
        *,
        model: str | None = None,
        temperature: float = 0.7,
    ) -> Any:
        """Return a runnable Gemini model bound with the given LangChain tools."""
        llm = self._build_chat_model(model=model, temperature=temperature)
        return llm.bind_tools(tools)
