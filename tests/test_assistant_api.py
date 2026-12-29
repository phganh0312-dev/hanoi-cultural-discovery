import asyncio
import json
from types import SimpleNamespace

from app.routers import assistant as assistant_router
from app.routers.assistant import AssistantSearchContext
from app.schemas.assistant import AssistantChatRequest
from app.services.assistant_scope import (
    AssistantScope,
    OUT_OF_SCOPE_REPLY,
    UNCLEAR_REPLY,
    classify_assistant_scope,
)
from app.services.assistant_search import SearchCriteria


def make_context(mode, places=(), *, clarification=None, broad_discovery=False):
    return AssistantSearchContext(
        mode=mode,
        places=list(places),
        tags=[],
        categories=[],
        criteria=SearchCriteria(),
        clarification=clarification,
        broad_discovery=broad_discovery,
    )


def test_scope_classifier_distinguishes_out_of_scope_from_unclear():
    assert classify_assistant_scope("Viết code tính đạo hàm") is AssistantScope.OUT_OF_SCOPE
    assert classify_assistant_scope("2 + 2 bằng bao nhiêu?") is AssistantScope.OUT_OF_SCOPE
    assert classify_assistant_scope("Lịch sử thế giới là gì?") is AssistantScope.OUT_OF_SCOPE
    assert classify_assistant_scope("Giúp mình với") is AssistantScope.UNCLEAR


def test_event_search_is_in_scope():
    assert classify_assistant_scope("Có triển lãm nào cuối tuần không?") is AssistantScope.IN_SCOPE


def test_general_exploration_requests_are_in_scope():
    requests = (
        "T muốn một địa điểm vui chơi cho thú vị.",
        "Gợi ý cho t một nơi mới mẻ đi.",
        "Có chỗ nào yên tĩnh để khám phá không?",
        "T muốn tìm hiểu văn hóa truyền thống Hà Nội.",
    )

    assert all(classify_assistant_scope(request) is AssistantScope.IN_SCOPE for request in requests)


def test_followups_to_recommendations_are_in_scope_with_history():
    history = [{"role": "assistant", "content": "Bạn có thể cân nhắc Văn Miếu - Quốc Tử Giám."}]
    place_index = [{"place_id": "P001", "name": "Văn Miếu - Quốc Tử Giám"}]

    for request in (
        "Có địa điểm nào khác không?",
        "Có nơi nào tương tự địa điểm vừa gợi ý không?",
    ):
        assert classify_assistant_scope(
            request,
            history=history,
            place_name_index=place_index,
        ) is AssistantScope.IN_SCOPE


def test_broad_exploration_fetches_a_database_backed_diverse_shortlist(monkeypatch):
    rows = [
        {
            "place_id": "P001",
            "name": "Di tích A",
            "category_id": "C1",
            "category": "Di tích",
            "description": "Lưu giữ dấu tích lịch sử.",
            "tags": [],
        },
        {
            "place_id": "P002",
            "name": "Di tích B",
            "category_id": "C1",
            "category": "Di tích",
            "description": "Giới thiệu một công trình cổ.",
            "tags": [],
        },
        {
            "place_id": "P003",
            "name": "Làng nghề C",
            "category_id": "C2",
            "category": "Làng nghề",
            "description": "Giới thiệu một nghề thủ công.",
            "tags": [],
        },
        {
            "place_id": "P004",
            "name": "Không gian nghệ thuật D",
            "category_id": "C3",
            "category": "Nghệ thuật",
            "description": "Trưng bày tác phẩm nghệ thuật.",
            "tags": [],
        },
    ]

    class FakeCursor:
        def close(self):
            return None

    class FakeConnection:
        def cursor(self, **_kwargs):
            return FakeCursor()

        def close(self):
            return None

    monkeypatch.setattr(assistant_router, "get_connection", FakeConnection)
    monkeypatch.setattr(assistant_router, "fetch_search_catalogue", lambda _cursor: ([], [], []))
    monkeypatch.setattr(assistant_router, "fetch_place_name_index", lambda _cursor: [])
    monkeypatch.setattr(assistant_router, "fetch_place_rows", lambda _cursor, _criteria: rows)

    context = assistant_router.fetch_place_context("Gợi ý cho t một nơi mới mẻ đi.", None)

    assert context.mode == "recommendation"
    assert context.broad_discovery is True
    assert [place["place_id"] for place in context.places] == ["P001", "P003", "P004", "P002"]
    assert len(context.places) <= assistant_router.MAX_DISCOVERY_CANDIDATES

    soft_preference_context = assistant_router.fetch_place_context("Muốn đi đâu đó chill.", None)
    assert soft_preference_context.mode == "recommendation"
    assert soft_preference_context.broad_discovery is True
    assert soft_preference_context.relaxed_preferences is True
    assert [place["place_id"] for place in soft_preference_context.places]


def test_other_followup_excludes_places_already_recommended_in_history(monkeypatch):
    rows = [
        {"place_id": "P001", "name": "Di tích A", "category_id": "C1", "category": "Di tích", "description": "Lịch sử."},
        {"place_id": "P002", "name": "Làng nghề B", "category_id": "C2", "category": "Làng nghề", "description": "Nghề thủ công."},
        {"place_id": "P003", "name": "Không gian C", "category_id": "C3", "category": "Nghệ thuật", "description": "Không gian nghệ thuật."},
    ]
    previous_places = [rows[0], rows[2]]

    class FakeCursor:
        def close(self):
            return None

    class FakeConnection:
        def cursor(self, **_kwargs):
            return FakeCursor()

        def close(self):
            return None

    monkeypatch.setattr(assistant_router, "get_connection", FakeConnection)
    monkeypatch.setattr(assistant_router, "fetch_search_catalogue", lambda _cursor: ([], [], []))
    monkeypatch.setattr(
        assistant_router,
        "fetch_place_name_index",
        lambda _cursor: [{"place_id": row["place_id"], "name": row["name"]} for row in rows],
    )
    monkeypatch.setattr(assistant_router, "fetch_place_rows", lambda _cursor, _criteria: rows)
    monkeypatch.setattr(assistant_router, "fetch_places_by_ids", lambda _cursor, _ids: previous_places)

    context = assistant_router.fetch_place_context(
        "Có địa điểm nào khác không?",
        None,
        [
            {"role": "user", "content": "Gợi ý địa điểm văn hóa."},
            {"role": "assistant", "content": "Bạn có thể cân nhắc Di tích A và Không gian C."},
        ],
    )

    assert context.mode == "recommendation"
    assert [place["place_id"] for place in context.places] == ["P002"]


def test_selected_place_does_not_turn_a_new_preference_search_into_place_chat(monkeypatch):
    selected = {
        "place_id": "P001",
        "name": "Di tích A",
        "category_id": "C1",
        "category": "Di tích",
        "description": "Dấu tích lịch sử.",
        "tags": [],
    }
    candidate = {
        "place_id": "P002",
        "name": "Không gian yên tĩnh B",
        "category_id": "C2",
        "category": "Không gian văn hóa",
        "description": "Nơi lưu giữ tư liệu văn hóa.",
        "tags": [{"Tag_id": "T0007", "Name": "Yên tĩnh"}],
    }

    class FakeCursor:
        def close(self):
            return None

    class FakeConnection:
        def cursor(self, **_kwargs):
            return FakeCursor()

        def close(self):
            return None

    monkeypatch.setattr(assistant_router, "get_connection", FakeConnection)
    monkeypatch.setattr(
        assistant_router,
        "fetch_search_catalogue",
        lambda _cursor: ([{"Tag_id": "T0007", "Name": "Yên tĩnh"}], [], []),
    )
    monkeypatch.setattr(assistant_router, "fetch_place_name_index", lambda _cursor: [])
    monkeypatch.setattr(assistant_router, "fetch_place_by_id", lambda _cursor, _place_id: selected)
    monkeypatch.setattr(assistant_router, "fetch_place_rows", lambda _cursor, _criteria: [candidate])

    context = assistant_router.fetch_place_context(
        "Thế nếu t muốn nơi yên tĩnh thì sao?",
        "P001",
    )

    assert context.mode == "recommendation"
    assert [place["place_id"] for place in context.places] == ["P002"]


def test_similar_followup_uses_the_place_named_in_previous_assistant_reply(monkeypatch):
    reference = {
        "place_id": "P001",
        "name": "Di tích A",
        "category_id": "C1",
        "category": "Di tích",
        "description": "Lưu giữ dấu tích lịch sử.",
        "tags": [{"Tag_id": "T0002", "Name": "Văn hóa"}],
    }
    similar = {
        "place_id": "P002",
        "name": "Di tích B",
        "category_id": "C1",
        "category": "Di tích",
        "description": "Giới thiệu một công trình cổ.",
        "tags": [{"Tag_id": "T0002", "Name": "Văn hóa"}],
    }
    different = {
        "place_id": "P003",
        "name": "Không gian C",
        "category_id": "C3",
        "category": "Nghệ thuật",
        "description": "Không gian nghệ thuật.",
        "tags": [{"Tag_id": "T0050", "Name": "Sôi động"}],
    }

    class FakeCursor:
        def close(self):
            return None

    class FakeConnection:
        def cursor(self, **_kwargs):
            return FakeCursor()

        def close(self):
            return None

    monkeypatch.setattr(assistant_router, "get_connection", FakeConnection)
    monkeypatch.setattr(
        assistant_router,
        "fetch_search_catalogue",
        lambda _cursor: ([
            {"Tag_id": "T0002", "Name": "Văn hóa"},
            {"Tag_id": "T0050", "Name": "Sôi động"},
        ], [], []),
    )
    monkeypatch.setattr(
        assistant_router,
        "fetch_place_name_index",
        lambda _cursor: [
            {"place_id": item["place_id"], "name": item["name"]}
            for item in (reference, similar, different)
        ],
    )
    monkeypatch.setattr(assistant_router, "fetch_places_by_ids", lambda _cursor, _ids: [reference])
    monkeypatch.setattr(
        assistant_router,
        "fetch_place_rows",
        lambda _cursor, _criteria: [similar, different],
    )

    context = assistant_router.fetch_place_context(
        "Có nơi nào tương tự địa điểm vừa gợi ý không?",
        None,
        [
            {"role": "user", "content": "Tìm một địa điểm văn hóa."},
            {"role": "assistant", "content": "Bạn có thể cân nhắc Di tích A."},
        ],
    )

    assert context.mode == "recommendation"
    assert context.reference_places is not None
    assert [place["place_id"] for place in context.reference_places] == ["P001"]
    assert [place["place_id"] for place in context.places] == ["P002"]


def test_known_place_search_criteria_are_in_scope_without_exact_search_phrase():
    assert classify_assistant_scope(
        "Thế nếu t muốn nơi yên tĩnh thì sao?",
        has_place_search_criteria=True,
    ) is AssistantScope.IN_SCOPE


def test_historical_question_about_known_place_is_in_scope():
    place_index = [{"place_id": "P001", "name": "Văn Miếu - Quốc Tử Giám"}]

    scope = classify_assistant_scope(
        "Văn Miếu - Quốc Tử Giám được xây dựng khi nào?",
        place_name_index=place_index,
    )

    assert scope is AssistantScope.IN_SCOPE

    related_scope = classify_assistant_scope(
        "Lịch sử thế giới được trưng bày ở Bảo tàng Lịch sử Việt Nam thế nào?",
        place_name_index=[{"place_id": "P002", "name": "Bảo tàng Lịch sử Việt Nam"}],
    )
    assert related_scope is AssistantScope.IN_SCOPE


def test_followup_about_selected_or_previously_discussed_place_is_in_scope():
    assert classify_assistant_scope(
        "Kể thêm về nơi này nhé", selected_place_id="P001"
    ) is AssistantScope.IN_SCOPE
    assert classify_assistant_scope(
        "Nói thêm về lịch sử nơi đó",
        history=[{"role": "assistant", "content": "Bạn có thể cân nhắc Văn Miếu - Quốc Tử Giám."}],
        place_name_index=[{"place_id": "P001", "name": "Văn Miếu - Quốc Tử Giám"}],
    ) is AssistantScope.IN_SCOPE


def test_out_of_scope_route_returns_fixed_reply_without_openai(monkeypatch):
    monkeypatch.setattr(
        assistant_router,
        "fetch_place_context",
        lambda *_args: make_context("out_of_scope"),
    )

    def fail_if_called(**_kwargs):
        raise AssertionError("OpenAI must not be called for an out-of-scope request")

    monkeypatch.setattr(assistant_router, "AsyncOpenAI", fail_if_called)
    response = asyncio.run(
        assistant_router.chat_with_companion(AssistantChatRequest(message="Viết code tính đạo hàm"))
    )

    assert response.model_dump() == {"answer": OUT_OF_SCOPE_REPLY, "places": []}


def test_unclear_route_asks_for_context_without_openai(monkeypatch):
    monkeypatch.setattr(
        assistant_router,
        "fetch_place_context",
        lambda *_args: make_context("unclear", clarification=UNCLEAR_REPLY),
    )
    monkeypatch.setattr(
        assistant_router,
        "AsyncOpenAI",
        lambda **_kwargs: (_ for _ in ()).throw(AssertionError("OpenAI should not classify unclear input")),
    )

    response = asyncio.run(
        assistant_router.chat_with_companion(AssistantChatRequest(message="Giúp mình với"))
    )

    assert response.answer == UNCLEAR_REPLY
    assert response.places == []


def test_no_results_route_returns_empty_places(monkeypatch):
    monkeypatch.setattr(
        assistant_router,
        "fetch_place_context",
        lambda *_args: make_context("no_results"),
    )

    response = asyncio.run(
        assistant_router.chat_with_companion(AssistantChatRequest(message="Tìm nơi yên tĩnh"))
    )

    assert response.answer
    assert response.places == []


def test_recommendation_response_uses_only_database_candidate_rows(monkeypatch):
    first = {
        "place_id": "P002",
        "name": "Nhà hát B",
        "address": None,
        "image_url": None,
        "description": "Không gian biểu diễn nghệ thuật.",
        "tags": [],
    }
    second = {
        "place_id": "P001",
        "name": "Bảo tàng A",
        "address": "Ba Đình",
        "image_url": "/images/a.jpg",
        "description": "Giới thiệu lịch sử Hà Nội.",
        "tags": [],
    }
    context = make_context("recommendation", [second, first])
    monkeypatch.setattr(assistant_router, "fetch_place_context", lambda *_args: context)
    monkeypatch.setattr(
        assistant_router,
        "_rank_with_openai",
        lambda *_args: asyncio.sleep(0, result=[first, second]),
    )
    monkeypatch.setenv("OPENAI_API_KEY", "test-only-placeholder")

    response = asyncio.run(
        assistant_router.chat_with_companion(AssistantChatRequest(message="Gợi ý địa điểm văn hóa"))
    )
    payload = response.model_dump()

    assert set(payload) == {"answer", "places"}
    assert [place["place_id"] for place in payload["places"]] == ["P002", "P001"]
    assert payload["places"][0]["name"] == first["name"]
    assert payload["places"][0]["address"] is None
    assert payload["places"][0]["image_url"] is None


def test_broad_exploration_returns_database_cards_in_one_ranker_call(monkeypatch):
    first = {
        "place_id": "P001",
        "name": "Di tích A",
        "category_id": "C1",
        "category": "Di tích",
        "description": "Lưu giữ dấu tích lịch sử.",
        "address": None,
        "image_url": None,
        "tags": [],
    }
    second = {
        "place_id": "P002",
        "name": "Làng nghề B",
        "category_id": "C2",
        "category": "Nghề truyền thống",
        "description": "Giới thiệu quy trình làm sản phẩm thủ công.",
        "address": "Ba Đình",
        "image_url": None,
        "tags": [],
    }
    context = make_context("recommendation", [first, second], broad_discovery=True)
    calls = []

    async def ranker(*args):
        calls.append(args)
        return [second, first]

    monkeypatch.setattr(assistant_router, "fetch_place_context", lambda *_args: context)
    monkeypatch.setattr(assistant_router, "_rank_with_openai", ranker)
    monkeypatch.setenv("OPENAI_API_KEY", "test-only-placeholder")

    response = asyncio.run(
        assistant_router.chat_with_companion(
            AssistantChatRequest(message="Gợi ý cho t một nơi mới mẻ đi.")
        )
    )

    assert len(calls) == 1
    assert calls[0][3] == "Gợi ý cho t một nơi mới mẻ đi."
    assert response.places[0].place_id == "P002"
    assert response.places[1].place_id == "P001"
    assert "UNCLEAR" not in response.answer
    assert first["description"] in response.answer
    assert "Làng nghề B" in response.answer
    assert "ít phổ biến" not in response.answer


def test_model_ranking_keeps_valid_ids_in_model_order(monkeypatch):
    async def create_completion(**_kwargs):
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content='{"place_ids":["P002","P999","P001","P002"]}'
                    )
                )
            ],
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

    places = [{"place_id": "P001"}, {"place_id": "P002"}]
    monkeypatch.setattr(assistant_router, "AsyncOpenAI", lambda **_kwargs: FakeClient())

    selected = asyncio.run(
        assistant_router._rank_with_openai(
            make_context("recommendation", places),
            "test-model",
            "test-only-placeholder",
        )
    )

    assert [place["place_id"] for place in selected] == ["P002", "P001"]


def test_broad_discovery_ranking_uses_query_context_and_keeps_verified_ids(monkeypatch):
    first = {"place_id": "P001", "name": "Di tích A", "category": "Di tích"}
    second = {"place_id": "P002", "name": "Làng nghề B", "category": "Làng nghề"}
    third = {"place_id": "P003", "name": "Không gian nghệ thuật C", "category": "Nghệ thuật"}
    context = make_context("recommendation", [first, second, third], broad_discovery=True)
    captured = []

    async def create_completion(**kwargs):
        captured.append(kwargs)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content='{"place_ids":["P003"]}'))],
            usage=SimpleNamespace(prompt_tokens=120, completion_tokens=8, total_tokens=128),
        )

    class FakeClient:
        def __init__(self):
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=create_completion))

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

    monkeypatch.setattr(assistant_router, "AsyncOpenAI", lambda **_kwargs: FakeClient())

    selected = asyncio.run(
        assistant_router._rank_with_openai(
            context,
            "test-model",
            "test-only-placeholder",
            "Gợi ý cho t một nơi mới mẻ đi.",
            [
                {"role": "user", "content": "T muốn khám phá văn hóa."},
                {"role": "assistant", "content": "Mình có thể gợi ý vài địa điểm."},
            ],
        )
    )
    payload = json.loads(captured[0]["messages"][1]["content"])

    assert len(captured) == 1
    assert payload["current_user_request"] == "Gợi ý cho t một nơi mới mẻ đi."
    assert len(payload["recent_conversation"]) == 2
    assert payload["broad_discovery"] is True
    assert [place["place_id"] for place in selected] == ["P003", "P001", "P002"]
