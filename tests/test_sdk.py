"""Tests for the GiantContext SDK."""

import asyncio
import time

import httpx

from giantcontext import (
    GiantContext,
    GiantContextConfig,
    GiantContextTimeoutError,
    create_giant_context,
)


def test_create_giant_context():
    """Test creating an SDK instance."""
    gc = create_giant_context(api_key="gct_test_key")
    assert isinstance(gc, GiantContext)


def test_config_defaults():
    """Test configuration defaults."""
    config = GiantContextConfig(api_key="gct_test")
    assert config.api_key == "gct_test"
    assert config.base_url == "https://api.giantcontext.com"
    assert config.timeout == 30.0


def test_config_custom():
    """Test custom configuration."""
    config = GiantContextConfig(
        api_key="gct_test",
        base_url="https://custom.api.com",
        timeout=60.0,
    )
    assert config.api_key == "gct_test"
    assert config.base_url == "https://custom.api.com"
    assert config.timeout == 60.0


def test_resources_exist():
    """Test that resource classes are accessible."""
    gc = create_giant_context(api_key="gct_test")
    # Check some common resources exist
    assert hasattr(gc, "projects")
    assert hasattr(gc, "chat")
    assert hasattr(gc, "me")


def test_every_request_says_it_came_from_the_sdk():
    """Every request the client sends, the token exchange included, carries x-source sdk."""
    gc = create_giant_context(api_key="gct_test")
    assert gc._client._client.headers["x-source"] == "sdk"


# A call's timeout, its own or the client's, ends it with GiantContextTimeoutError
# and runs until the body is read, so an answer that stops part way is cut off too.


def _client_answering(gc, answer):
    """Point the SDK at a transport whose token exchange answers and whose calls answer with `answer`."""

    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/auth/token":
            return httpx.Response(
                200, json={"token": "jwt", "expiresAt": "2999-01-01T00:00:00Z"}
            )
        return await answer(request)

    gc._client._client = httpx.AsyncClient(
        base_url="https://api.test", transport=httpx.MockTransport(handler)
    )


async def _no_answer(request: httpx.Request) -> httpx.Response:
    await asyncio.sleep(3600)
    return httpx.Response(200, json={})


async def _stalled_body(request: httpx.Request) -> httpx.Response:
    async def body():
        yield b'{"data":'
        await asyncio.sleep(3600)

    return httpx.Response(200, content=body())


def _timeout_of(call) -> GiantContextTimeoutError:
    try:
        asyncio.run(call)
    except GiantContextTimeoutError as error:
        return error
    raise AssertionError("the call answered")


def test_a_call_ends_at_its_own_timeout():
    gc = create_giant_context(api_key="gct_test", timeout=60.0)
    _client_answering(gc, _no_answer)
    started = time.monotonic()
    error = _timeout_of(gc.me.get_me(timeout=0.05))
    assert error.timeout == 0.05
    assert str(error).startswith("No answer in 0.05 s: GET /me")
    assert time.monotonic() - started < 5


def test_a_call_whose_body_stops_part_way_is_ended():
    gc = create_giant_context(api_key="gct_test")
    _client_answering(gc, _stalled_body)
    assert _timeout_of(gc.me.get_me(timeout=0.05)).timeout == 0.05


def test_a_call_takes_the_clients_timeout_when_it_names_none():
    gc = create_giant_context(api_key="gct_test", timeout=0.05)
    _client_answering(gc, _no_answer)
    assert _timeout_of(gc.me.get_me()).timeout == 0.05


def test_a_call_answered_in_time_answers_as_before():
    async def answer(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"id": "me"})

    gc = create_giant_context(api_key="gct_test")
    _client_answering(gc, answer)
    assert asyncio.run(gc.me.get_me(timeout=1.0)) == {"id": "me"}


def test_a_list_in_a_query_goes_as_the_key_once_per_value():
    """The API reads a list only as the key once per value, so a list must not arrive as one value."""
    sent = []

    async def answer(request: httpx.Request) -> httpx.Response:
        sent.append(request.url.params.get_list("blockTypes"))
        return httpx.Response(200, json={"data": []})

    gc = create_giant_context(api_key="gct_test")
    _client_answering(gc, answer)
    asyncio.run(
        gc.builder.search_content("org-1", "project-1", block_types=["hero", "text"])
    )
    assert sent == [["hero", "text"]]
