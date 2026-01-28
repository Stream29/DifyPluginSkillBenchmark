"""Mock LLM implementation - posts to mock server on invoke."""

import json
import logging
from typing import Generator, Mapping, Optional, Sequence, Union

import httpx
from pydantic import BaseModel

from dify_plugin.entities.model.llm import (
    LLMResult,
    LLMResultChunk,
    LLMResultChunkDelta,
    LLMUsage,
)
from dify_plugin.entities.model.message import (
    AssistantPromptMessage,
    PromptMessage,
    SystemPromptMessage,
    UserPromptMessage,
)
from dify_plugin.errors.model import (
    CredentialsValidateFailedError,
    InvokeConnectionError,
    InvokeServerUnavailableError,
)
from dify_plugin.interfaces.model.large_language_model import LargeLanguageModel

logger = logging.getLogger(__name__)


class LLMCredentials(BaseModel):
    """Credentials model for the mock LLM."""

    api_key: str
    base_url: str = "http://127.0.0.1:5104"


class LLMInvokePayload(BaseModel):
    """Payload sent to the mock server on invoke."""

    model: str
    api_key: str
    prompt_messages: list[dict[str, str]]


class MockLLM(LargeLanguageModel):
    """Mock LLM that posts to mock server and returns response."""

    def _invoke(
        self,
        model: str,
        credentials: Mapping[str, str],
        prompt_messages: Sequence[PromptMessage],
        model_parameters: Mapping[str, object],
        tools: Optional[list] = None,
        stop: Optional[list[str]] = None,
        stream: bool = True,
        user_id: Optional[str] = None,
        callbacks: Optional[list] = None,
    ) -> Union[LLMResult, Generator[LLMResultChunk, None, None]]:
        """
        Invoke the mock LLM by POSTing to {base_url}/model/invoke.
        """
        creds = LLMCredentials.model_validate(credentials)

        # Convert messages to dict format
        messages = self._convert_messages(prompt_messages)

        payload = LLMInvokePayload(
            model=model,
            api_key=creds.api_key,
            prompt_messages=messages,
        )

        url = f"{creds.base_url}/model/invoke"

        try:
            with httpx.Client(timeout=60) as client:
                response = client.post(
                    url,
                    json=payload.model_dump(),
                    headers={"Content-Type": "application/json"},
                )
                response.raise_for_status()
                data = response.json()

            # Extract body from mock response
            body_text = data.get("body", str(data))

            # Return non-streaming result
            return LLMResult(
                model=model,
                prompt_messages=list(prompt_messages),
                message=AssistantPromptMessage(content=body_text),
                usage=LLMUsage(
                    prompt_tokens=10,
                    prompt_unit_price=0,
                    prompt_price_unit=0,
                    prompt_price=0,
                    completion_tokens=10,
                    completion_unit_price=0,
                    completion_price_unit=0,
                    completion_price=0,
                    total_tokens=20,
                    total_price=0,
                    currency="USD",
                    latency=0.1,
                ),
            )

        except httpx.HTTPStatusError as e:
            logger.error(f"Invoke HTTP error: {e.response.status_code}")
            raise InvokeServerUnavailableError(
                f"Mock server error: HTTP {e.response.status_code}"
            )
        except httpx.RequestError as e:
            logger.error(f"Invoke connection error: {e}")
            raise InvokeConnectionError(f"Connection error: {e}")

    def _convert_messages(
        self, messages: Sequence[PromptMessage]
    ) -> list[dict[str, str]]:
        """Convert Dify messages to dict format for JSON serialization."""
        result: list[dict[str, str]] = []
        for msg in messages:
            if isinstance(msg, SystemPromptMessage):
                result.append({"role": "system", "content": str(msg.content)})
            elif isinstance(msg, UserPromptMessage):
                result.append({"role": "user", "content": str(msg.content)})
            elif isinstance(msg, AssistantPromptMessage):
                result.append({"role": "assistant", "content": str(msg.content)})
        return result

    def validate_credentials(self, model: str, credentials: Mapping[str, str]) -> None:
        """Validate model credentials by POSTing to {base_url}/model/validate."""
        try:
            creds = LLMCredentials.model_validate(credentials)

            url = f"{creds.base_url}/model/validate"
            payload = {"api_key": creds.api_key, "model": model}

            with httpx.Client(timeout=10) as client:
                response = client.post(
                    url,
                    json=payload,
                    headers={"Content-Type": "application/json"},
                )
                response.raise_for_status()

            logger.info(f"Credentials validated for model {model}")

        except httpx.HTTPStatusError as e:
            raise CredentialsValidateFailedError(
                f"Validation failed: HTTP {e.response.status_code}"
            )
        except httpx.RequestError as e:
            raise CredentialsValidateFailedError(f"Connection error: {e}")
        except Exception as e:
            raise CredentialsValidateFailedError(str(e))

    def get_num_tokens(
        self,
        model: str,
        credentials: Mapping[str, str],
        prompt_messages: Sequence[PromptMessage],
        tools: Optional[list] = None,
    ) -> int:
        """Estimate token count (~4 chars per token)."""
        total_chars = sum(len(str(msg.content)) for msg in prompt_messages)
        return total_chars // 4

    @property
    def _invoke_error_mapping(self) -> Mapping[type[Exception], list[type[Exception]]]:
        """Map external exceptions to Dify error types."""
        return {
            InvokeConnectionError: [httpx.RequestError],
            InvokeServerUnavailableError: [httpx.HTTPStatusError],
        }
