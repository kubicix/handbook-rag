import json
import re
from typing import Any

import httpx

from handbook_rag.llm.client import ChatResult, LlmOutputError, LlmUnavailable

FALLBACK_SCHEMA_NAME = "response"


async def _post(http: httpx.AsyncClient, url: str, api_key: str, body: dict[str, Any]) -> Any:
    """POST a JSON body and return the decoded JSON response.

    Transport failures and every non-2xx status raise LlmUnavailable: the endpoint cannot serve
    the request, and repeating it unchanged would not help. A 2xx body that is not JSON raises
    LlmOutputError.
    """
    try:
        response = await http.post(url, json=body, headers={"Authorization": f"Bearer {api_key}"})
    except httpx.HTTPError as exc:
        raise LlmUnavailable(f"{type(exc).__name__} calling {url}: {exc}") from exc
    if not response.is_success:
        raise LlmUnavailable(f"HTTP {response.status_code} from {url}: {response.text[:200]}")
    try:
        return response.json()
    except ValueError as exc:
        raise LlmOutputError(f"response from {url} is not JSON") from exc


class OpenAICompatChat:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout_s: float,
        http: httpx.AsyncClient | None = None,
        reasoning_effort: str | None = None,
    ) -> None:
        self._url = f"{base_url.rstrip('/')}/chat/completions"
        self._reasoning_effort = reasoning_effort
        self._api_key = api_key
        self._model = model
        self._http = http or httpx.AsyncClient(timeout=timeout_s)

    async def complete_json(
        self,
        *,
        system: str,
        user: str,
        schema: dict[str, Any],
        temperature: float = 0.0,
        seed: int | None = 7,
    ) -> ChatResult:
        name = re.sub(r"[^A-Za-z0-9_-]", "_", str(schema.get("title") or FALLBACK_SCHEMA_NAME))
        body: dict[str, Any] = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": temperature,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": name, "schema": schema, "strict": True},
            },
        }
        if seed is not None:
            body["seed"] = seed
        if self._reasoning_effort is not None:
            body["reasoning_effort"] = self._reasoning_effort
        payload = await _post(self._http, self._url, self._api_key, body)
        try:
            content = payload["choices"][0]["message"]["content"]
            data = json.loads(content)
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise LlmOutputError(f"unusable chat completion: {exc}") from exc
        if not isinstance(data, dict):
            raise LlmOutputError("model content is JSON but not an object")
        usage = payload.get("usage") or {}
        return ChatResult(
            data=data,
            model=str(payload.get("model") or self._model),
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
        )


class OpenAICompatEmbedder:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        http: httpx.AsyncClient | None = None,
        *,
        timeout_s: float = 60.0,
    ) -> None:
        self._url = f"{base_url.rstrip('/')}/embeddings"
        self._api_key = api_key
        self._model = model
        self._http = http or httpx.AsyncClient(timeout=timeout_s)
        self._dimension: int | None = None
        self.slug = re.sub(r"[^a-z0-9]", "-", model)

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        payload = await _post(
            self._http, self._url, self._api_key, {"model": self._model, "input": texts}
        )
        try:
            items = sorted(payload["data"], key=lambda item: item["index"])
            vectors = [[float(x) for x in item["embedding"]] for item in items]
        except (KeyError, TypeError, ValueError) as exc:
            raise LlmOutputError(f"unusable embeddings response: {exc}") from exc
        if len(vectors) != len(texts):
            raise LlmOutputError(f"asked for {len(texts)} embeddings, got {len(vectors)}")
        return vectors

    async def dimension(self) -> int:
        if self._dimension is None:
            self._dimension = len((await self.embed(["probe"]))[0])
        return self._dimension
