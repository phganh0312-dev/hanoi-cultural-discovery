"""Scope and event-intent checks for the Hanoi cultural-map assistant."""

from __future__ import annotations

from enum import Enum
from typing import Any, Mapping, Sequence

from app.services.assistant_search import (
    find_place_mentions,
    has_broad_discovery_intent,
    is_followup_message,
    normalize_text,
)


class AssistantScope(str, Enum):
    IN_SCOPE = "in_scope"
    OUT_OF_SCOPE = "out_of_scope"
    UNCLEAR = "unclear"


OUT_OF_SCOPE_REPLY = (
    "Xin lỗi, mình hiện chỉ hỗ trợ tìm kiếm và khám phá các địa điểm văn hóa, nghệ thuật, "
    "sự kiện và hoạt động giao lưu tại Hà Nội. Bạn có thể hỏi mình về địa điểm muốn tham quan, "
    "trải nghiệm văn hóa hoặc sự kiện đang diễn ra nhé!"
)

UNCLEAR_REPLY = (
    "Bạn muốn tìm địa điểm, tìm hiểu thông tin văn hóa ở Hà Nội hay xem sự kiện nào? "
    "Cho mình thêm một chút ngữ cảnh nhé."
)

PLACE_SEARCH_PHRASES = (
    "tim dia diem",
    "tim noi",
    "goi y dia diem",
    "goi y noi",
    "co dia diem nao",
    "co noi nao",
    "co cho nao",
    "dia diem nao",
    "noi nao phu hop",
    "cho nao phu hop",
    "di dau",
    "tham quan",
    "kham pha dia diem",
    "muon tham quan",
)

CULTURAL_TOPICS = (
    "van hoa",
    "nghe thuat",
    "lich su",
    "di tich",
    "di san",
    "lang nghe",
    "nghe truyen thong",
    "nghe thu cong",
    "kien truc co",
    "bao tang",
    "khong gian giao luu",
    "truyen thong ha noi",
)

CULTURAL_QUESTION_CUES = (
    "la gi",
    "vi sao",
    "tai sao",
    "nguon goc",
    "y nghia",
    "ke ve",
    "tim hieu",
    "cho biet",
    "duoc hinh thanh",
    "duoc xay dung",
    "co lich su",
    "ai",
    "bao gio",
    "nam nao",
    "dac diem",
    "nhu the nao",
)

EVENT_TOPICS = (
    "su kien",
    "le hoi",
    "hoat dong van hoa",
    "hoat dong nghe thuat",
    "trien lam",
    "chuong trinh van hoa",
    "lich bieu dien",
    "dem nhac",
    "bieu dien nghe thuat",
)

EVENT_QUESTION_CUES = (
    "co",
    "nao",
    "tim",
    "goi y",
    "dien ra",
    "khi nao",
    "o dau",
    "cuoi tuan",
    "sap toi",
    "dang mo",
    "dang dien ra",
    "lich",
)

PLACE_DETAIL_CUES = (
    "dia diem nay",
    "noi nay",
    "cho nay",
    "dia diem dang xem",
    "lich su",
    "dia chi",
    "gia ve",
    "gia vao cua",
    "gio mo cua",
    "gio hoat dong",
    "ke ve",
    "gioi thieu",
    "hoat dong",
    "su kien",
    "co gi",
    "dang mo cua",
    "co dang mo",
    "noi them",
    "ke them",
    "giai thich them",
    "cho biet them",
    "the nao",
    "ra sao",
    "o do",
    "cho do",
    "noi do",
)

GREETING_CUES = ("xin chao", "chao ban", "hello", "hi ban")

EXPLICIT_OFF_TOPIC_REQUESTS = (
    "viet code",
    "viet chuong trinh",
    "lap trinh",
    "sua loi code",
    "giai phuong trinh",
    "giai bai tap",
    "toan hoc",
    "phep tinh",
    "tinh toan",
    "2 + 2",
    "tinh dao ham",
    "du bao thoi tiet",
    "gia co phieu",
    "gia vang",
    "ket qua bong da",
    "viet email",
    "dich sang tieng anh",
    "dich sang tieng viet",
    "cong thuc nau an",
    "cach nau an",
    "tu van tinh cam",
)

GENERAL_HISTORY_TOPICS = ("lich su the gioi",)


def _contains_any(text: str, phrases: Sequence[str]) -> bool:
    padded_text = f" {text} "
    return any(f" {normalize_text(phrase)} " in padded_text for phrase in phrases)


def _content(item: Any) -> str:
    if isinstance(item, Mapping):
        value = item.get("content")
    else:
        value = getattr(item, "content", None)
    return value if isinstance(value, str) else ""


def is_event_request(message: str) -> bool:
    """Recognize a request about event/activity records, not a bare topic word."""
    text = normalize_text(message)
    return _contains_any(text, EVENT_TOPICS) and _contains_any(text, EVENT_QUESTION_CUES)


def classify_assistant_scope(
    message: str,
    *,
    selected_place_id: str | None = None,
    history: Sequence[Any] = (),
    place_name_index: Sequence[Mapping[str, Any]] = (),
    has_place_search_criteria: bool = False,
) -> AssistantScope:
    """Use request intent and known conversation context to classify scope.

    Unknown or underspecified requests remain UNCLEAR so a cultural-map query is
    not rejected merely because it does not match a fixed search phrase.
    """
    text = normalize_text(message)
    if _contains_any(text, EXPLICIT_OFF_TOPIC_REQUESTS):
        return AssistantScope.OUT_OF_SCOPE

    mentioned_places = find_place_mentions(message, place_name_index)
    if (
        _contains_any(text, GENERAL_HISTORY_TOPICS)
        and not selected_place_id
        and not mentioned_places
    ):
        return AssistantScope.OUT_OF_SCOPE

    if mentioned_places:
        return AssistantScope.IN_SCOPE

    if has_place_search_criteria or has_broad_discovery_intent(message):
        return AssistantScope.IN_SCOPE

    if selected_place_id and (
        _contains_any(text, PLACE_DETAIL_CUES) or is_followup_message(message)
    ):
        return AssistantScope.IN_SCOPE

    if (_contains_any(text, PLACE_DETAIL_CUES) or is_followup_message(message)) and any(
        find_place_mentions(_content(item), place_name_index) for item in history
    ):
        return AssistantScope.IN_SCOPE

    if _contains_any(text, PLACE_SEARCH_PHRASES):
        return AssistantScope.IN_SCOPE

    if is_event_request(message):
        return AssistantScope.IN_SCOPE

    if _contains_any(text, CULTURAL_TOPICS) and (
        _contains_any(text, CULTURAL_QUESTION_CUES) or "?" in message or "？" in message
    ):
        return AssistantScope.IN_SCOPE

    if _contains_any(text, GREETING_CUES):
        return AssistantScope.IN_SCOPE

    return AssistantScope.UNCLEAR
