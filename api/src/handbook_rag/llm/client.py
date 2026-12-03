from dataclasses import dataclass
from typing import Any, Protocol


class LlmUnavailable(Exception):
    """The model endpoint could not be reached or refused the request."""


class LlmOutputError(Exception):
    """The model endpoint answered, but the answer is not usable."""


@dataclass(frozen=True)
class ChatResult:
    data: dict[str, Any]
    model: str
    prompt_tokens: int | None
    completion_tokens: int | None


class ChatClient(Protocol):
    async def complete_json(
        self,
        *,
        system: str,
        user: str,
        schema: dict[str, Any],
        temperature: float = 0.0,
        seed: int | None = 7,
    ) -> ChatResult: ...


class Embedder(Protocol):
    slug: str

    async def embed(self, texts: list[str]) -> list[list[float]]: ...

    async def dimension(self) -> int: ...
