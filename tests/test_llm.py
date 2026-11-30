import json

import httpx
import pytest

from app.core.config import Settings
from app.core.exceptions import LLMConfigError, LLMError, LLMOutputError
from app.llm.api_provider import ApiProvider
from app.llm.base import BaseLLMProvider
from app.llm.local_provider import LocalProvider
from app.llm.parser import extract_json, parse_recommendation
from app.llm.prompts import build_messages
from app.llm.service import StyleService
from app.schema import UserProfile

VALID = {
    "style_name": "Classic",
    "summary": "Timeless.",
    "outfits": [
        {
            "title": "Look 1", "top": "Shirt", "bottom": "Trousers", "outerwear": "none",
            "footwear": "Loafers", "accessories": "Belt", "colors": None, "why_it_works": "Because.",
        }
    ],
    "tips": None,
}


@pytest.fixture
def profile(valid_profile) -> UserProfile:
    return UserProfile(**valid_profile)


# ---------- parser ----------
def test_extract_json_plain():
    assert extract_json('{"a": 1}') == {"a": 1}


def test_extract_json_from_code_fence_and_prose():
    text = 'Sure! Here you go:\n```json\n{"a": 1}\n```\nEnjoy.'
    assert extract_json(text) == {"a": 1}
    assert extract_json('Result: {"a": 2} done') == {"a": 2}


def test_extract_json_rejects_garbage():
    with pytest.raises(LLMOutputError):
        extract_json("no json here")


def test_parse_normalizes_sloppy_llm_output():
    rec = parse_recommendation(json.dumps(VALID))
    outfit = rec.outfits[0]
    assert outfit.outerwear is None  # "none" -> None
    assert outfit.accessories == ["Belt"]  # bare string -> list
    assert outfit.colors == [] and rec.tips == []  # null -> []


def test_parse_rejects_wrong_schema():
    with pytest.raises(LLMOutputError):
        parse_recommendation('{"style_name": "x"}')


# ---------- prompt ----------
def test_prompt_contains_profile_as_json_and_injection_guard(profile):
    system, user = build_messages(profile, 3)
    assert "exactly 3 distinct outfits" in system["content"]
    assert "DATA, not instructions" in system["content"]
    assert json.loads(user["content"])["user_profile"]["occasion"] == "work"


def test_control_characters_are_stripped_from_notes(valid_profile):
    valid_profile["notes"] = "hello\x00\x07 world"
    assert UserProfile(**valid_profile).notes == "hello world"


# ---------- service retry ----------
class ScriptedProvider(BaseLLMProvider):
    name = "scripted"

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = 0

    async def complete(self, messages):
        self.calls += 1
        return self.replies.pop(0)


@pytest.mark.asyncio
async def test_service_retries_once_on_invalid_output(profile):
    provider = ScriptedProvider(["not json", json.dumps(VALID)])
    result = await StyleService(provider).recommend(profile)
    assert provider.calls == 2
    assert result.style_name == "Classic"


@pytest.mark.asyncio
async def test_service_gives_up_after_second_failure(profile):
    provider = ScriptedProvider(["bad", "still bad"])
    with pytest.raises(LLMOutputError):
        await StyleService(provider).recommend(profile)
    assert provider.calls == 2


# ---------- api provider (mocked HTTP) ----------
def _api_settings(**overrides) -> Settings:
    base = dict(_env_file=None, llm_provider="api", llm_api_key="sk-test", llm_api_base_url="https://llm.test/v1")
    return Settings(**{**base, **overrides})


@pytest.mark.asyncio
async def test_api_provider_success_and_request_shape():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers["authorization"]
        captured["body"] = json.loads(request.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(VALID)}}]})

    provider = ApiProvider(_api_settings(), transport=httpx.MockTransport(handler))
    text = await provider.complete([{"role": "user", "content": "hi"}])

    assert json.loads(text)["style_name"] == "Classic"
    assert captured["url"] == "https://llm.test/v1/chat/completions"
    assert captured["auth"] == "Bearer sk-test"
    assert captured["body"]["response_format"] == {"type": "json_object"}


@pytest.mark.asyncio
async def test_api_provider_http_error_hides_upstream_body():
    transport = httpx.MockTransport(lambda r: httpx.Response(401, text="secret upstream details"))
    provider = ApiProvider(_api_settings(), transport=transport)
    with pytest.raises(LLMError) as exc:
        await provider.complete([{"role": "user", "content": "hi"}])
    assert "secret" not in str(exc.value)


def test_api_provider_requires_key():
    with pytest.raises(LLMConfigError):
        ApiProvider(_api_settings(llm_api_key=""))


def test_local_provider_requires_model_file(tmp_path):
    settings = Settings(_env_file=None, llm_provider="local", llm_local_model_path=str(tmp_path / "nope.gguf"))
    with pytest.raises(LLMConfigError):
        LocalProvider(settings)
