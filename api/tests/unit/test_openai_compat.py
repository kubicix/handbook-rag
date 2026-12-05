import json
from collections.abc import Callable

import httpx
import pytest

from handbook_rag.llm.client import ChatResult, LlmOutputError, LlmUnavailable
from handbook_rag.llm.openai_compat import OpenAICompatChat, OpenAICompatEmbedder

Handler = Callable[[httpx.Request], httpx.Response]


def client_with(handler: Handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def chat_response(content: str) -> httpx.Response:
    return httpx.Response(200, json={"model": "m", "choices": [{"message": {"content": content}}]})


async def test_chat_sends_json_schema_and_parses_content() -> None:
    seen: dict = {}
    headers: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(json.loads(request.content))
        headers.update(request.headers)
        headers["url"] = str(request.url)
        return httpx.Response(
            200,
            json={
                "model": "m",
                "choices": [{"message": {"content": '{"a": 1}'}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 3},
            },
        )

    chat = OpenAICompatChat("http://x/v1", "k", "m", 60, http=client_with(handler))
    result = await chat.complete_json(system="s", user="u", schema={"title": "T", "type": "object"})
    assert result == ChatResult(data={"a": 1}, model="m", prompt_tokens=10, completion_tokens=3)
    assert seen["model"] == "m"
    assert seen["temperature"] == 0.0 and seen["seed"] == 7
    assert seen["response_format"] == {
        "type": "json_schema",
        "json_schema": {"name": "T", "schema": {"title": "T", "type": "object"}, "strict": True},
    }
    assert [m["role"] for m in seen["messages"]] == ["system", "user"]
    assert [m["content"] for m in seen["messages"]] == ["s", "u"]
    assert headers["authorization"] == "Bearer k"
    assert headers["url"] == "http://x/v1/chat/completions"


async def _chat_body(**kwargs: object) -> dict:
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(json.loads(request.content))
        return chat_response("{}")

    chat = OpenAICompatChat("http://x/v1", "k", "m", 60, http=client_with(handler), **kwargs)  # type: ignore[arg-type]
    await chat.complete_json(system="s", user="u", schema={"type": "object"})
    return seen


async def test_chat_sends_reasoning_effort_when_configured() -> None:
    assert (await _chat_body(reasoning_effort="none"))["reasoning_effort"] == "none"


async def test_chat_omits_reasoning_effort_by_default() -> None:
    assert "reasoning_effort" not in await _chat_body()


async def test_chat_without_usage_gives_none_token_counts() -> None:
    chat = OpenAICompatChat(
        "http://x/v1/", "k", "m", 60, http=client_with(lambda r: chat_response("{}"))
    )
    result = await chat.complete_json(system="s", user="u", schema={"type": "object"})
    assert result.prompt_tokens is None and result.completion_tokens is None


@pytest.mark.parametrize("content", ["sorry", "[1, 2]", ""])
async def test_chat_non_json_content_raises_output_error(content: str) -> None:
    chat = OpenAICompatChat(
        "http://x/v1", "k", "m", 60, http=client_with(lambda r: chat_response(content))
    )
    with pytest.raises(LlmOutputError):
        await chat.complete_json(system="s", user="u", schema={"title": "T"})


async def test_chat_unexpected_body_shape_raises_output_error() -> None:
    chat = OpenAICompatChat(
        "http://x/v1",
        "k",
        "m",
        60,
        http=client_with(lambda r: httpx.Response(200, json={"oops": 1})),
    )
    with pytest.raises(LlmOutputError):
        await chat.complete_json(system="s", user="u", schema={"title": "T"})


def _raise(exc: Exception) -> Handler:
    def handler(request: httpx.Request) -> httpx.Response:
        raise exc

    return handler


@pytest.mark.parametrize(
    "handler",
    [
        _raise(httpx.ConnectError("refused")),
        _raise(httpx.ReadTimeout("slow")),
        lambda r: httpx.Response(503, text="busy"),
        lambda r: httpx.Response(500, text="boom"),
        lambda r: httpx.Response(404, text="model not found"),
    ],
    ids=["connect-error", "read-timeout", "http-503", "http-500", "http-404"],
)
async def test_chat_transport_and_http_errors_raise_unavailable(handler: Handler) -> None:
    chat = OpenAICompatChat("http://x/v1", "k", "m", 60, http=client_with(handler))
    with pytest.raises(LlmUnavailable):
        await chat.complete_json(system="s", user="u", schema={"title": "T"})


async def test_embed_keeps_input_order_and_probes_dimension_once() -> None:
    requests: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "http://x/v1/embeddings"
        assert request.headers["authorization"] == "Bearer k"
        body = json.loads(request.content)
        requests.append(body)
        # Return the items out of order; the "index" field is authoritative.
        data = [
            {"index": i, "embedding": [float(i), 0.5, 0.25]} for i, _ in enumerate(body["input"])
        ]
        return httpx.Response(200, json={"data": list(reversed(data))})

    embedder = OpenAICompatEmbedder("http://x/v1", "k", "e", http=client_with(handler))
    vectors = await embedder.embed(["a", "b"])
    assert requests == [{"model": "e", "input": ["a", "b"]}]
    assert vectors == [[0.0, 0.5, 0.25], [1.0, 0.5, 0.25]]

    requests.clear()
    assert await embedder.dimension() == 3
    assert await embedder.dimension() == 3
    assert requests == [{"model": "e", "input": ["probe"]}]


async def test_embed_empty_list_makes_no_request() -> None:
    embedder = OpenAICompatEmbedder(
        "http://x/v1", "k", "e", http=client_with(_raise(AssertionError()))
    )
    assert await embedder.embed([]) == []


async def test_embed_errors_map_to_unavailable_and_output_error() -> None:
    down = OpenAICompatEmbedder(
        "http://x/v1", "k", "e", http=client_with(_raise(httpx.ConnectError("x")))
    )
    with pytest.raises(LlmUnavailable):
        await down.embed(["a"])
    bad = OpenAICompatEmbedder(
        "http://x/v1", "k", "e", http=client_with(lambda r: httpx.Response(200, json={"data": []}))
    )
    with pytest.raises(LlmOutputError):
        await bad.embed(["a"])


@pytest.mark.parametrize(
    ("model", "slug"),
    [("bge-m3:567m", "bge-m3-567m"), ("BGE/M3_v2", "-----3-v2")],
)
def test_embedder_slug_replaces_non_alphanumerics(model: str, slug: str) -> None:
    embedder = OpenAICompatEmbedder(
        "http://x/v1", "k", model, http=client_with(_raise(AssertionError()))
    )
    assert embedder.slug == slug
