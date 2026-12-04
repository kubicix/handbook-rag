import hashlib
import json
import math
from pathlib import Path
from typing import Any

from handbook_rag.llm.client import ChatResult

STUB_DIMENSION = 64
DEFAULTS: dict[str, dict[str, Any]] = {
    "LlmAnswer": {"kind": "no_basis", "answer_text": "", "citations": []},
    "BasisDate": {"date": None},
}


class StubEmbedder:
    """Hashes lower-cased character trigrams into 64 buckets and L2-normalises."""

    slug = "stub64"

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    async def dimension(self) -> int:
        return STUB_DIMENSION

    @staticmethod
    def _vector(text: str) -> list[float]:
        text = text.lower()
        # Text shorter than a trigram is hashed whole, so the vector is never all zeros.
        grams = [text[i : i + 3] for i in range(len(text) - 2)] or [text]
        vector = [0.0] * STUB_DIMENSION
        for gram in grams:
            digest = hashlib.blake2b(gram.encode("utf-8"), digest_size=8).digest()
            vector[int.from_bytes(digest, "big") % STUB_DIMENSION] += 1.0
        norm = math.sqrt(sum(x * x for x in vector))
        return [x / norm for x in vector]


class StubChat:
    """Answers from a JSON script: a list of {"schema", "match", "data"} entries.

    An entry applies when its schema equals the request schema's title and its match text is a
    substring of the user message. The first applicable entry wins.
    """

    def __init__(self, script: Path | None) -> None:
        self._entries: list[dict[str, Any]] = (
            json.loads(script.read_text(encoding="utf-8")) if script else []
        )

    async def complete_json(
        self,
        *,
        system: str,
        user: str,
        schema: dict[str, Any],
        temperature: float = 0.0,
        seed: int | None = 7,
    ) -> ChatResult:
        title = schema.get("title")
        for entry in self._entries:
            if entry["schema"] == title and entry["match"] in user:
                return ChatResult(
                    data=entry["data"], model="stub", prompt_tokens=None, completion_tokens=None
                )
        data = dict(DEFAULTS.get(str(title), {}))
        return ChatResult(data=data, model="stub", prompt_tokens=None, completion_tokens=None)
