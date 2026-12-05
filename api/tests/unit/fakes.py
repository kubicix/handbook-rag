from typing import Any

from handbook_rag.llm.client import ChatResult


class FakeChat:
    """Returns the next item of `outputs` per call; an exception item is raised."""

    def __init__(self, outputs: list[Any], model: str = "fake-model") -> None:
        self._outputs = list(outputs)
        self._model = model
        self.calls: list[dict[str, Any]] = []
        self.users: list[str] = []

    async def complete_json(
        self,
        *,
        system: str,
        user: str,
        schema: dict[str, Any],
        temperature: float = 0.0,
        seed: int | None = 7,
    ) -> ChatResult:
        self.calls.append({"system": system, "user": user, "schema": schema})
        self.users.append(user)
        item = self._outputs.pop(0)
        if isinstance(item, Exception):
            raise item
        return ChatResult(data=item, model=self._model, prompt_tokens=None, completion_tokens=None)
