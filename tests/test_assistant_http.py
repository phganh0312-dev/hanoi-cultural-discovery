from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from openai import OpenAIError

from app.routers import assistant as assistant_router
from app.routers.assistant import AssistantSearchContext
from app.services.assistant_search import SearchCriteria
from app.services.assistant_scope import OUT_OF_SCOPE_REPLY, UNCLEAR_REPLY


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(assistant_router.router)
    with TestClient(app) as test_client:
        yield test_client


def make_context(mode, places=(), *, criteria=None, tags=(), categories=()):
    return AssistantSearchContext(
        mode=mode,
        places=list(places),
        tags=list(tags),
        categories=list(categories),
        criteria=criteria or SearchCriteria(),
    )


def recommendation_places():
    first = {
        "place_id": "P001",
        "name": "Địa điểm thứ nhất",
        "address": "Ba Đình, Hà Nội",
        "image_url": "/media/first.jpg",
        "description": "Không gian giới thiệu văn hóa Hà Nội.",
        "tags": [],
    }
    second = {
        "place_id": "P002",
        "name": "Địa điểm thứ hai",
        "address": None,
        "image_url": None,
        "description": "Nơi lưu giữ tư liệu văn hóa.",
        "tags": [
            {
                "Tag_id": "T0007",
                "Name": "Yên tĩnh",
                "Description": "Có không gian phù hợp để quan sát và tìm hiểu.",
            }
        ],
        "_assistant_match_reasons": {
            "tag_ids": ["T0007"],
            "category_ids": [],
            "description_phrases": [],
            "ward": None,
            "price_conditions": None,
        },
    }
    return first, second


def fake_openai_client(*, content=None, error=None):
    async def create_completion(**_kwargs):
        if error is not None:
            raise error
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
            usage=None,
        )

    class FakeClient:
        def __init__(self):
            self.chat = SimpleNamespace(
                completions=SimpleNamespace(create=create_completion)
            )

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

    return lambda **_kwargs: FakeClient()


def test_http_out_of_scope_returns_schema_and_does_not_call_openai(client, monkeypatch):
    monkeypatch.setattr(
        assistant_router,
        "fetch_place_context",
        lambda *_args, **_kwargs: make_context("out_of_scope"),
    )
    monkeypatch.setattr(
        assistant_router,
        "AsyncOpenAI",
        lambda **_kwargs: (_ for _ in ()).throw(AssertionError("OpenAI must not be called")),
    )

    response = client.post(
        "/assistant/chat",
        json={"message": "Viết code tính đạo hàm", "history": [], "selected_place_id": None},
    )

    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == {"answer", "places"}
    assert payload["answer"] == OUT_OF_SCOPE_REPLY
    assert payload["places"] == []


def test_http_unclear_asks_for_clarification_without_openai(client, monkeypatch):
    context = make_context("unclear")
    context.clarification = UNCLEAR_REPLY
    monkeypatch.setattr(assistant_router, "fetch_place_context", lambda *_args, **_kwargs: context)
    monkeypatch.setattr(
        assistant_router,
        "AsyncOpenAI",
        lambda **_kwargs: (_ for _ in ()).throw(AssertionError("OpenAI must not be called")),
    )

    response = client.post("/assistant/chat", json={"message": "Giúp mình với"})

    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == {"answer", "places"}
    assert "muốn tìm địa điểm" in payload["answer"]
    assert payload["places"] == []


def test_http_does_not_read_journal_without_explicit_consent(client, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    context = make_context("clarification")
    context.clarification = UNCLEAR_REPLY
    monkeypatch.setattr(assistant_router, "fetch_place_context", lambda *_args, **_kwargs: context)
    monkeypatch.setattr(
        assistant_router,
        "get_current_user",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("Journal access must not authenticate or load without consent")),
    )
    monkeypatch.setattr(
        assistant_router,
        "fetch_personal_journal_context",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("Journal must not be read without consent")),
    )

    response = client.post("/assistant/chat", json={"message": "Giúp mình với"})

    assert response.status_code == 200
    assert response.json()["answer"] == UNCLEAR_REPLY


def test_http_journal_consent_is_scoped_to_authenticated_user(client, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    journal = [{"place_id": "P001", "place_name": "Địa điểm riêng", "content": "Thích nơi yên tĩnh"}]
    loaded_users = []
    passed_contexts = []
    context = make_context("clarification")
    context.clarification = UNCLEAR_REPLY
    monkeypatch.setattr(assistant_router, "get_current_user", lambda token: {"user_id": 42})

    def load_journal(user_id):
        loaded_users.append(user_id)
        return journal

    def load_place_context(*_args, **kwargs):
        passed_contexts.append(kwargs.get("personal_context"))
        return context

    monkeypatch.setattr(assistant_router, "fetch_personal_journal_context", load_journal)
    monkeypatch.setattr(assistant_router, "fetch_place_context", load_place_context)

    response = client.post(
        "/assistant/chat",
        json={"message": "Giúp mình với", "allow_personal_context": True},
    )

    assert response.status_code == 200
    assert loaded_users == [42]
    assert passed_contexts == [journal]


def test_http_journal_consent_requires_an_active_login(client, monkeypatch):
    monkeypatch.setattr(
        assistant_router,
        "fetch_personal_journal_context",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("Do not query a journal without a valid session")),
    )

    response = client.post(
        "/assistant/chat",
        json={"message": "Gợi ý một nơi", "allow_personal_context": True},
    )

    assert response.status_code == 401


def test_http_recommendations_serialize_full_cards_in_model_order(client, monkeypatch):
    first, second = recommendation_places()
    context = make_context(
        "recommendation",
        [first, second],
        criteria=SearchCriteria(tag_weights={"T0007": 4}, certain_tag_ids={"T0007"}),
    )
    monkeypatch.setattr(assistant_router, "fetch_place_context", lambda *_args, **_kwargs: context)
    monkeypatch.setattr(
        assistant_router,
        "AsyncOpenAI",
        fake_openai_client(content='{"place_ids":["P002","UNKNOWN","P001","P002"]}'),
    )
    monkeypatch.setenv("OPENAI_API_KEY", "test-only-placeholder")

    response = client.post("/assistant/chat", json={"message": "Tìm nơi yên tĩnh"})

    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == {"answer", "places"}
    assert [place["place_id"] for place in payload["places"]] == ["P002", "P001"]
    for card in payload["places"]:
        assert set(card) == {"place_id", "name", "address", "image_url", "tags", "reason"}
        assert isinstance(card["tags"], list)
        assert isinstance(card["reason"], str) and card["reason"]

    first_card = payload["places"][0]
    assert first_card["name"] == second["name"]
    assert first_card["address"] is None
    assert first_card["image_url"] is None
    assert first_card["tags"] == [{"tag_id": "T0007", "name": "Yên tĩnh"}]
    assert "Có không gian phù hợp" in first_card["reason"]
    assert payload["places"][1]["address"] == first["address"]
    assert payload["places"][1]["image_url"] == first["image_url"]


def test_http_no_results_returns_answer_and_empty_cards(client, monkeypatch):
    monkeypatch.setattr(
        assistant_router,
        "fetch_place_context",
        lambda *_args, **_kwargs: make_context("no_results", criteria=SearchCriteria()),
    )
    monkeypatch.setattr(
        assistant_router,
        "AsyncOpenAI",
        lambda **_kwargs: (_ for _ in ()).throw(AssertionError("OpenAI must not be called")),
    )

    response = client.post("/assistant/chat", json={"message": "Tìm nơi phù hợp"})

    assert response.status_code == 200
    payload = response.json()
    assert isinstance(payload["answer"], str) and payload["answer"]
    assert payload["places"] == []


def test_http_openai_error_is_sanitized(client, monkeypatch):
    first, second = recommendation_places()
    context = make_context("recommendation", [first, second])
    monkeypatch.setattr(assistant_router, "fetch_place_context", lambda *_args, **_kwargs: context)
    monkeypatch.setattr(
        assistant_router,
        "AsyncOpenAI",
        fake_openai_client(error=OpenAIError("sensitive-openai-detail")),
    )
    monkeypatch.setenv("OPENAI_API_KEY", "test-api-key-must-not-appear")

    response = client.post("/assistant/chat", json={"message": "Gợi ý địa điểm"})

    assert response.status_code == 502
    assert "sensitive-openai-detail" not in response.text
    assert "test-api-key-must-not-appear" not in response.text
    assert "OPENAI_API_KEY" not in response.text
