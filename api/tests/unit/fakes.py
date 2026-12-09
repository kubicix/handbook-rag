from typing import Any

from handbook_rag.llm.client import ChatResult
from handbook_rag.retrieval.service import Hit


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


def hit(clause_id: str, text: str = "Metin.", **kw) -> Hit:
    base = dict(
        rank=1,
        passage_id=clause_id,
        clause_ids=[clause_id],
        score=1.0,
        doc_id=clause_id.split("/")[0],
        doc_title="Doc",
        heading="Başlık",
        text=text,
        version=None,
        valid_from=None,
        valid_to=None,
        validity_basis=None,
        basis_question=None,
    )
    base.update(kw)
    return Hit(**base)


class FakeSearch:
    """Records the keyword arguments of every `search` call and returns canned hits."""

    def __init__(self, hits: list[Hit] | None = None) -> None:
        self.hits = hits if hits is not None else []
        self.calls: list[dict[str, Any]] = []
        self.error: Exception | None = None

    def fail_with(self, error: Exception) -> None:
        self.error = error

    async def search(self, **kwargs: Any) -> list[Hit]:
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return list(self.hits)
