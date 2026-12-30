"""Database-backed retrieval helpers for the cultural-map assistant."""

from __future__ import annotations

import math
import re
from threading import Lock
from time import monotonic
import unicodedata
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any, Iterable, Mapping, Sequence


MAX_SEARCH_RESULTS = 5
MAX_CANDIDATE_SCAN = 500
MAX_TEXT_PHRASES = 18
MAX_ASSISTANT_EVENT_SCAN = 100
MAX_ASSISTANT_EVENT_RESULTS = 10
MAX_ASSISTANT_EVENT_SCHEDULES = 200
SEARCH_REFERENCE_CACHE_TTL_SECONDS = 60
_search_reference_cache_lock = Lock()
_search_reference_cache: tuple[
    float,
    tuple[dict[str, Any], ...],
    tuple[dict[str, Any], ...],
    tuple[str, ...],
    tuple[dict[str, Any], ...],
] | None = None
_search_reference_cache_generation = 0


# Alias targets are names from the current Tag table. Every target is resolved
# against the live catalogue before it can become a search criterion.
CERTAIN_TAG_ALIASES: dict[str, str] = {
    "it on": "Yên tĩnh",
    "it nguoi": "Yên tĩnh",
    "it nguoi toi": "Yên tĩnh",
    "khong on": "Yên tĩnh",
    "khong dong": "Yên tĩnh",
    "thua vang": "Yên tĩnh",
    "thua khach": "Yên tĩnh",
    "vang ve": "Yên tĩnh",
    "vang lang": "Yên tĩnh",
    "yen ang": "Yên tĩnh",
    "yen lang": "Yên tĩnh",
    "yen a": "Yên tĩnh",
}

POSSIBLE_TAG_ALIASES: dict[str, str] = {
    "binh yen": "Yên tĩnh",
    "dong vui": "Nhộn nhịp",
    "soi noi": "Sôi động",
    "thu thai": "Chill",
    "thu gian": "Chill",
    "nao nhiet": "Náo nhiệt",
    "nhieu nguoi": "Nhộn nhịp",
}

STOP_WORDS = {
    "ban", "biet", "cho", "co", "cua", "di", "dia", "diem", "duoc",
    "gi", "giup", "goi", "hay", "ha", "hanoi", "khong", "la", "lam",
    "minh", "mot", "muon", "nao", "nen", "noi", "toi", "tim", "va",
    "voi", "y", "the", "nhe", "a", "o", "tai", "den", "mot", "mien", "phi",
    "mat", "free", "duoi", "toi", "da", "qua", "tu", "nghin", "ngan",
    "dong", "k", "d", "gan", "hon", "tuong", "giong", "khac", "them",
    "nua", "day", "cuoi", "tuan", "lich", "trinh", "tham", "quan", "kham",
    "pha",
}

PLACE_RECOMMENDATION_PHRASES = (
    "goi y", "di dau", "tim", "tham quan", "kham pha", "dia diem", "cho nao",
    "co noi nao", "cuoi tuan", "lich trinh", "van hoa",
)

BROAD_DISCOVERY_PHRASES = (
    "di dau do", "muon mot noi", "muon mot dia diem", "di choi",
    "vui choi", "doi gio", "moi me", "tim noi thu vi", "tim dia diem thu vi",
)

SUGGESTION_CONTEXT_PHRASES = (
    "mot noi", "mot dia diem", "dia diem", "noi nao", "cho nao", "di dau",
    "di choi", "vui choi", "tham quan", "kham pha", "van hoa", "nghe thuat",
    "lich su", "lang nghe", "moi me",
)

DISCOVERY_PHRASES = PLACE_RECOMMENDATION_PHRASES + BROAD_DISCOVERY_PHRASES + (
    "thu vi", "chill", "thu gian", "thu thai",
)

SIMILAR_PHRASES = ("tuong tu", "giong nhu", "giong dia diem")
OTHER_PHRASES = (
    "noi khac", "cho khac", "dia diem khac", "noi nao khac", "cho nao khac",
    "dia diem nao khac", "con noi nao", "con cho nao", "con dia diem nao",
    "moi me hon", "khac nua", "khac di", "them nua",
)
NEARBY_PHRASES = ("gan hon", "gan hon nua", "o gan day hon")


def normalize_text(value: str | None) -> str:
    """Fold Vietnamese accents and punctuation while preserving word phrases."""
    if not value:
        return ""
    text = value.casefold().replace("đ", "d")
    text = unicodedata.normalize("NFD", text)
    text = "".join(char for char in text if unicodedata.category(char) != "Mn")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def _normalize_price_text(value: str) -> str:
    text = value.casefold().replace("đ", "d")
    text = unicodedata.normalize("NFD", text)
    text = "".join(char for char in text if unicodedata.category(char) != "Mn")
    text = re.sub(r"(?<=\d)[,.](?=\d)", ".", text)
    text = re.sub(r"[^a-z0-9.,-]+", " ", text)
    return " ".join(text.split())


def _contains_phrase(text: str, phrase: str) -> bool:
    if not text or not phrase:
        return False
    return re.search(rf"(?<![a-z0-9]){re.escape(phrase)}(?![a-z0-9])", text) is not None


def _phrase_is_negated(text: str, start: int) -> bool:
    prefix = text[max(0, start - 30):start].rstrip()
    return re.search(
        r"(?:khong(?:\s+(?:muon|can|thich))?(?:\s+(?:mot|noi|cho|dia diem))?|tranh|ne|dung)\s*$",
        prefix,
    ) is not None


def _phrase_is_required(text: str, start: int) -> bool:
    prefix = text[max(0, start - 40):start].rstrip()
    return re.search(
        r"(?:bat buoc(?:\s+phai)?|phai|chi|nhat dinh)(?:\s+(?:la|co|tim|muon|di|den|mot|noi|cho|dia diem))*\s*$",
        prefix,
    ) is not None


def _matching_position(text: str, phrase: str) -> int | None:
    match = re.search(rf"(?<![a-z0-9]){re.escape(phrase)}(?![a-z0-9])", text)
    return match.start() if match else None


@dataclass
class SearchCriteria:
    certain_tag_ids: set[str] = field(default_factory=set)
    possible_tag_ids: set[str] = field(default_factory=set)
    tag_weights: dict[str, int] = field(default_factory=dict)
    required_tag_ids: set[str] = field(default_factory=set)
    excluded_tag_ids: set[str] = field(default_factory=set)
    category_weights: dict[str, int] = field(default_factory=dict)
    required_category_ids: set[str] = field(default_factory=set)
    personal_tag_ids: set[str] = field(default_factory=set)
    personal_category_ids: set[str] = field(default_factory=set)
    personal_text_phrases: set[str] = field(default_factory=set)
    ward: str | None = None
    free_only: bool = False
    paid_only: bool = False
    max_price: Decimal | None = None
    price_range: tuple[Decimal, Decimal] | None = None
    text_phrases: list[str] = field(default_factory=list)
    search_requested: bool = False
    similar_followup: bool = False
    other_followup: bool = False
    nearby_followup: bool = False

    @property
    def has_preferences(self) -> bool:
        return bool(self.tag_weights or self.category_weights or self.text_phrases)

    @property
    def has_hard_filters(self) -> bool:
        return bool(
            self.required_tag_ids
            or self.excluded_tag_ids
            or self.required_category_ids
            or self.ward
            or self.free_only
            or self.paid_only
            or self.max_price is not None
            or self.price_range is not None
        )


def _catalogue_by_normalized_name(rows: Iterable[Mapping[str, Any]]) -> dict[str, list[Mapping[str, Any]]]:
    result: dict[str, list[Mapping[str, Any]]] = {}
    for row in rows:
        name = normalize_text(str(row.get("Name") or row.get("name") or ""))
        if name:
            result.setdefault(name, []).append(row)
    return result


def _price_value(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None


def _parse_price_number(number: str, unit: str | None) -> Decimal:
    unit = (unit or "").casefold()
    if unit in {"d", "dong"}:
        return Decimal(number.replace(".", "").replace(",", "")) / Decimal(1000)
    if unit in {"k", "nghin", "ngan"}:
        return Decimal(number.replace(",", "."))
    if "." in number or "," in number:
        grouped = number.replace(",", ".")
        if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", grouped):
            return Decimal(grouped.replace(".", "")) / Decimal(1000)
        return Decimal(grouped)
    value = Decimal(number)
    return value / Decimal(1000) if value >= Decimal(10000) else value


def _parse_price_criteria(text: str, criteria: SearchCriteria) -> None:
    if any(_contains_phrase(text, phrase) for phrase in ("khong phai mien phi", "khong mien phi")):
        criteria.paid_only = True
        return

    if any(_contains_phrase(text, phrase) for phrase in ("mien phi", "khong mat phi", "khong co phi", "free", "khong ton tien")):
        criteria.free_only = True
        return

    if any(_contains_phrase(text, phrase) for phrase in ("co phi", "mat phi", "phai tra phi")):
        criteria.paid_only = True

    number = r"(\d+(?:[.,]\d+)*)\s*(k|nghin|ngan|dong|d)?"
    range_match = re.search(rf"(?:tu\s+)?{number}\s*(?:den|to|-)\s*{number}", text)
    if range_match:
        low = _parse_price_number(range_match.group(1), range_match.group(2))
        high = _parse_price_number(range_match.group(3), range_match.group(4))
        if low <= high:
            criteria.price_range = (low, high)
        return

    cap_match = re.search(rf"(?:duoi|toi da|khong qua|toi thieu khong qua)\s+{number}", text)
    if cap_match:
        criteria.max_price = _parse_price_number(cap_match.group(1), cap_match.group(2))


def _ward_variants(value: str) -> set[str]:
    normalized = normalize_text(value)
    variants = {normalized} if normalized else set()
    for prefix in ("phuong ", "xa ", "thi tran ", "quan ", "huyen "):
        if normalized.startswith(prefix):
            variants.add(normalized[len(prefix):])
    return {variant for variant in variants if variant}


def _build_text_phrases(text: str) -> list[str]:
    words = [word for word in text.split() if word not in STOP_WORDS]
    phrases: set[str] = set()
    for width in (4, 3, 2):
        for index in range(max(0, len(words) - width + 1)):
            phrase = " ".join(words[index:index + width])
            if len(phrase) >= 5:
                phrases.add(phrase)
    phrases.update(word for word in words if len(word) >= 5)
    return sorted(phrases, key=lambda phrase: (-len(phrase.split()), -len(phrase), phrase))[:MAX_TEXT_PHRASES]


def parse_search_criteria(
    message: str,
    tags: Sequence[Mapping[str, Any]],
    categories: Sequence[Mapping[str, Any]],
    wards: Sequence[str | None] = (),
) -> SearchCriteria:
    text = normalize_text(message)
    criteria = SearchCriteria(
        similar_followup=any(_contains_phrase(text, item) for item in SIMILAR_PHRASES),
        other_followup=any(_contains_phrase(text, item) for item in OTHER_PHRASES),
        nearby_followup=any(_contains_phrase(text, item) for item in NEARBY_PHRASES),
    )

    tag_catalogue = _catalogue_by_normalized_name(tags)
    tag_match_positions: dict[str, tuple[int, bool, int]] = {}
    for normalized_name, rows in tag_catalogue.items():
        position = _matching_position(text, normalized_name)
        if position is None:
            continue
        for row in rows:
            tag_id = str(row.get("Tag_id") or row.get("tag_id") or "")
            if tag_id:
                tag_match_positions[tag_id] = (position, _phrase_is_required(text, position), 4)

    for alias, canonical_name in CERTAIN_TAG_ALIASES.items():
        position = _matching_position(text, alias)
        if position is None:
            continue
        for row in tag_catalogue.get(normalize_text(canonical_name), []):
            tag_id = str(row.get("Tag_id") or row.get("tag_id") or "")
            if tag_id and (tag_id not in tag_match_positions or tag_match_positions[tag_id][2] < 3):
                tag_match_positions[tag_id] = (position, _phrase_is_required(text, position), 3)

    for alias, canonical_name in POSSIBLE_TAG_ALIASES.items():
        position = _matching_position(text, alias)
        if position is None:
            continue
        for row in tag_catalogue.get(normalize_text(canonical_name), []):
            tag_id = str(row.get("Tag_id") or row.get("tag_id") or "")
            if tag_id and (tag_id not in tag_match_positions or tag_match_positions[tag_id][2] < 1):
                tag_match_positions[tag_id] = (position, _phrase_is_required(text, position), 1)

    for tag_id, (position, required, weight) in tag_match_positions.items():
        if _phrase_is_negated(text, position):
            criteria.excluded_tag_ids.add(tag_id)
            continue
        criteria.tag_weights[tag_id] = weight
        if weight >= 3:
            criteria.certain_tag_ids.add(tag_id)
        else:
            criteria.possible_tag_ids.add(tag_id)
        if required:
            criteria.required_tag_ids.add(tag_id)

    category_catalogue = _catalogue_by_normalized_name(categories)
    for normalized_name, rows in category_catalogue.items():
        position = _matching_position(text, normalized_name)
        if position is None or _phrase_is_negated(text, position):
            continue
        for row in rows:
            category_id = str(row.get("Category_id") or row.get("category_id") or "")
            if not category_id:
                continue
            criteria.category_weights[category_id] = 3
            if _phrase_is_required(text, position):
                criteria.required_category_ids.add(category_id)

    normalized_wards = [
        (normalize_text(str(ward)), str(ward).strip())
        for ward in wards
        if ward and normalize_text(str(ward))
    ]
    matching_wards = [
        (normalized, original, _contains_phrase(text, normalized))
        for normalized, original in normalized_wards
        if any(_contains_phrase(text, variant) for variant in _ward_variants(normalized))
    ]
    if matching_wards:
        criteria.ward = max(matching_wards, key=lambda item: (item[2], len(item[0])))[1]

    _parse_price_criteria(_normalize_price_text(message), criteria)
    criteria.text_phrases = _build_text_phrases(text)
    criteria.search_requested = bool(
        criteria.tag_weights
        or criteria.excluded_tag_ids
        or criteria.category_weights
        or criteria.ward
        or criteria.free_only
        or criteria.paid_only
        or criteria.max_price is not None
        or criteria.price_range is not None
        or any(_contains_phrase(text, phrase) for phrase in DISCOVERY_PHRASES)
        or criteria.similar_followup
        or criteria.other_followup
        or criteria.nearby_followup
    )
    return criteria


def is_followup_message(message: str) -> bool:
    text = normalize_text(message)
    return any(
        _contains_phrase(text, phrase)
        for phrase in SIMILAR_PHRASES + OTHER_PHRASES + NEARBY_PHRASES
    )


def has_discovery_intent(message: str) -> bool:
    text = normalize_text(message)
    return any(_contains_phrase(text, phrase) for phrase in PLACE_RECOMMENDATION_PHRASES)


def has_broad_discovery_intent(message: str) -> bool:
    text = normalize_text(message)
    if any(_contains_phrase(text, phrase) for phrase in BROAD_DISCOVERY_PHRASES):
        return True
    return _contains_phrase(text, "goi y") and any(
        _contains_phrase(text, phrase) for phrase in SUGGESTION_CONTEXT_PHRASES
    )


def diversify_place_candidates(
    places: Sequence[Mapping[str, Any]],
    *,
    limit: int = MAX_SEARCH_RESULTS,
) -> list[dict[str, Any]]:
    """Prefer a varied discovery shortlist while keeping database rows intact."""
    remaining = [dict(place) for place in places]
    selected: list[dict[str, Any]] = []
    seen_categories: set[str] = set()
    seen_tags: set[str] = set()

    while remaining and len(selected) < max(0, limit):
        def diversity_score(item: tuple[int, dict[str, Any]]) -> tuple[int, int, int, int]:
            index, place = item
            place_id = str(place.get("place_id") or place.get("Place_id") or index)
            category = str(
                place.get("category_id") or place.get("Category_id")
                or place.get("category") or place.get("Category_name")
                or f"__place__:{place_id}"
            )
            new_tag_count = len(place_tag_ids(place) - seen_tags)
            description = place.get("description") or place.get("Description")
            return (int(category not in seen_categories), new_tag_count, int(bool(description)), -index)

        best_index, best_place = max(enumerate(remaining), key=diversity_score)
        selected.append(best_place)
        category = str(
            best_place.get("category_id") or best_place.get("Category_id")
            or best_place.get("category") or best_place.get("Category_name")
            or f"__place__:{best_place.get('place_id') or best_place.get('Place_id') or best_index}"
        )
        seen_categories.add(category)
        seen_tags.update(place_tag_ids(best_place))
        remaining.pop(best_index)

    return selected


def followup_requires_reference(
    criteria: SearchCriteria,
    reference_count: int,
) -> bool:
    if criteria.nearby_followup:
        return reference_count != 1
    if criteria.similar_followup:
        return reference_count == 0
    return criteria.other_followup and reference_count == 0


def latest_user_message(history: Sequence[Mapping[str, Any]]) -> str | None:
    for message in reversed(history):
        if message.get("role") == "user":
            content = message.get("content")
            return content if isinstance(content, str) and content.strip() else None
    return None


def latest_assistant_message(history: Sequence[Mapping[str, Any]]) -> str | None:
    for message in reversed(history):
        if message.get("role") == "assistant":
            content = message.get("content")
            return content if isinstance(content, str) and content.strip() else None
    return None


def find_place_mentions(
    text: str | None,
    places: Sequence[Mapping[str, Any]],
) -> list[str]:
    normalized_text = normalize_text(text)
    if not normalized_text:
        return []
    found: list[str] = []
    for place in places:
        name = str(place.get("name") or place.get("Name") or "")
        place_id = str(place.get("place_id") or place.get("Place_id") or "")
        normalized_name = normalize_text(name)
        if place_id and normalized_name and _contains_phrase(normalized_text, normalized_name):
            found.append(place_id)
    return list(dict.fromkeys(found))


def place_tag_ids(place: Mapping[str, Any]) -> set[str]:
    tags = place.get("tags") or place.get("Tags") or []
    result: set[str] = set()
    for tag in tags:
        if isinstance(tag, Mapping):
            tag_id = tag.get("Tag_id") or tag.get("tag_id")
        else:
            tag_id = tag
        if tag_id:
            result.add(str(tag_id))
    return result


def _price_matches(place: Mapping[str, Any], criteria: SearchCriteria) -> bool:
    min_price = _price_value(place.get("min_price", place.get("Min_price")))
    max_price = _price_value(place.get("max_price", place.get("Max_price")))

    if criteria.free_only and not (min_price == Decimal(0) and max_price == Decimal(0)):
        return False
    if criteria.paid_only and not (min_price is not None and min_price > 0):
        return False
    if criteria.max_price is not None and not (max_price is not None and max_price <= criteria.max_price):
        return False
    if criteria.price_range is not None:
        low, high = criteria.price_range
        if min_price is None or max_price is None or max_price < low or min_price > high:
            return False
    return True


def _hard_filters_match(place: Mapping[str, Any], criteria: SearchCriteria) -> bool:
    if not _price_matches(place, criteria):
        return False
    category_id = str(place.get("category_id") or place.get("Category_id") or "")
    if criteria.required_category_ids and category_id not in criteria.required_category_ids:
        return False
    tags = place_tag_ids(place)
    if not criteria.required_tag_ids.issubset(tags):
        return False
    if tags.intersection(criteria.excluded_tag_ids):
        return False
    if criteria.ward:
        ward = normalize_text(str(place.get("ward") or place.get("Ward") or ""))
        if not _contains_phrase(ward, normalize_text(criteria.ward)):
            return False
    return True


def place_match_reasons(
    place: Mapping[str, Any],
    criteria: SearchCriteria,
) -> dict[str, Any]:
    """Return source-specific evidence for the criteria a place satisfies."""
    tags = place_tag_ids(place)
    relevant_tag_ids = set(criteria.tag_weights) | criteria.required_tag_ids
    matched_tag_ids = sorted(tags.intersection(relevant_tag_ids))

    category_id = str(place.get("category_id") or place.get("Category_id") or "")
    relevant_category_ids = set(criteria.category_weights) | criteria.required_category_ids
    matched_category_ids = [category_id] if category_id in relevant_category_ids else []

    description = normalize_text(str(place.get("description") or place.get("Description") or ""))
    description_phrases = [phrase for phrase in criteria.text_phrases if _contains_phrase(description, phrase)]
    personal_description_phrases = [
        phrase for phrase in criteria.personal_text_phrases if _contains_phrase(description, phrase)
    ]

    place_ward = str(place.get("ward") or place.get("Ward") or "")
    matched_ward = (
        place_ward
        if criteria.ward and _contains_phrase(normalize_text(place_ward), normalize_text(criteria.ward))
        else None
    )

    price_conditions: dict[str, Any] = {}
    if criteria.free_only:
        price_conditions["free_only"] = True
    if criteria.paid_only:
        price_conditions["paid_only"] = True
    if criteria.max_price is not None:
        price_conditions["max_price_thousand_vnd"] = str(criteria.max_price)
    if criteria.price_range is not None:
        price_conditions["price_range_thousand_vnd"] = [str(value) for value in criteria.price_range]
    matched_price = price_conditions if price_conditions and _price_matches(place, criteria) else None

    return {
        "tag_ids": matched_tag_ids,
        "personal_tag_ids": sorted(tags.intersection(criteria.personal_tag_ids)),
        "category_ids": matched_category_ids,
        "personal_category_ids": [category_id] if category_id in criteria.personal_category_ids else [],
        "personal_description_phrases": personal_description_phrases,
        "description_phrases": description_phrases,
        "ward": matched_ward,
        "price_conditions": matched_price,
    }


def _distance_km(first: Mapping[str, Any], second: Mapping[str, Any]) -> float | None:
    def coordinate(place: Mapping[str, Any], key: str, alt: str) -> float | None:
        value = place.get(key, place.get(alt))
        try:
            return float(value) if value is not None else None
        except (TypeError, ValueError):
            return None

    lat1 = coordinate(first, "latitude", "Latitude")
    lon1 = coordinate(first, "longitude", "Longitude")
    lat2 = coordinate(second, "latitude", "Latitude")
    lon2 = coordinate(second, "longitude", "Longitude")
    if lat1 is None or lon1 is None or lat2 is None or lon2 is None:
        return None
    radius = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    value = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * radius * math.asin(min(1.0, math.sqrt(value)))


def has_coordinates(place: Mapping[str, Any]) -> bool:
    try:
        latitude = place.get("latitude", place.get("Latitude"))
        longitude = place.get("longitude", place.get("Longitude"))
        latitude_value = float(latitude)
        longitude_value = float(longitude)
        return -90 <= latitude_value <= 90 and -180 <= longitude_value <= 180
    except (TypeError, ValueError):
        return False


def rank_places(
    places: Sequence[Mapping[str, Any]],
    criteria: SearchCriteria,
    *,
    reference_places: Sequence[Mapping[str, Any]] = (),
    excluded_place_ids: Iterable[str] = (),
    limit: int = MAX_SEARCH_RESULTS,
) -> tuple[list[dict[str, Any]], bool]:
    """Apply hard filters, then rank partial tag/category/text matches."""
    excluded = {str(place_id) for place_id in excluded_place_ids}
    references = list(reference_places)
    reference_ids = {str(place.get("place_id") or place.get("Place_id") or "") for place in references}
    reference_ids.discard("")
    reference_tag_ids = set().union(*(place_tag_ids(place) for place in references)) if references else set()
    reference_categories = {
        str(place.get("category_id") or place.get("Category_id") or "")
        for place in references
        if place.get("category_id") or place.get("Category_id")
    }
    scored: list[tuple[int, int, int, int, int, float, str, dict[str, Any]]] = []

    for raw_place in places:
        place = dict(raw_place)
        place_id = str(place.get("place_id") or place.get("Place_id") or "")
        if not place_id or place_id in excluded or place_id in reference_ids:
            continue
        if not _hard_filters_match(place, criteria):
            continue

        tags = place_tag_ids(place)
        evidence = place_match_reasons(place, criteria)
        matched_tag_ids = evidence["tag_ids"]
        category_id = str(place.get("category_id") or place.get("Category_id") or "")
        tag_count = len(matched_tag_ids)
        tag_score = sum(criteria.tag_weights.get(tag_id, 1) for tag_id in matched_tag_ids)
        category_score = sum(weight for category, weight in criteria.category_weights.items() if category == category_id)
        text_score = len(evidence["description_phrases"])
        similarity_score = 0
        if references:
            similarity_score = len(tags.intersection(reference_tag_ids)) * 2
            if category_id and category_id in reference_categories:
                similarity_score += 1
        if criteria.similar_followup and references and similarity_score == 0:
            continue

        relevance = tag_score + category_score + text_score + similarity_score
        distance = min(
            (value for reference in references if (value := _distance_km(place, reference)) is not None),
            default=float("inf"),
        )
        if criteria.nearby_followup and references and math.isinf(distance):
            continue
        if criteria.nearby_followup and references and math.isinf(distance):
            continue
        place["_assistant_score"] = relevance
        place["_assistant_distance_km"] = None if math.isinf(distance) else distance
        place["_assistant_match_reasons"] = evidence
        scored.append((tag_count, tag_score, category_score, text_score, similarity_score, distance, place_id, place))

    positive = [
        item for item in scored
        if item[0] > 0 or item[1] > 0 or item[2] > 0 or item[3] > 0 or item[4] > 0
    ]
    relaxed_preferences = False
    if criteria.similar_followup and references:
        selected = positive
    elif criteria.has_preferences:
        if positive:
            selected = positive
        elif criteria.has_hard_filters:
            selected = scored
            relaxed_preferences = bool(scored)
        else:
            selected = []
    else:
        selected = scored

    if criteria.nearby_followup and references:
        selected.sort(key=lambda item: (item[5], -item[0], -item[1], -item[2], -item[3], -item[4], item[6]))
    else:
        selected.sort(key=lambda item: (-item[0], -item[1], -item[2], -item[3], -item[4], item[5], item[6]))
    return [item[7] for item in selected[:max(0, limit)]], relaxed_preferences


def criteria_summary(criteria: SearchCriteria, tags: Sequence[Mapping[str, Any]], categories: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    tag_names = {str(row.get("Tag_id") or row.get("tag_id")): str(row.get("Name") or row.get("name")) for row in tags}
    category_names = {str(row.get("Category_id") or row.get("category_id")): str(row.get("Name") or row.get("name")) for row in categories}
    return {
        "required_tags": [tag_names[tag_id] for tag_id in sorted(criteria.required_tag_ids) if tag_id in tag_names],
        "excluded_tags": [tag_names[tag_id] for tag_id in sorted(criteria.excluded_tag_ids) if tag_id in tag_names],
        "preferred_tags": [
            {"name": tag_names[tag_id], "confidence": "certain" if tag_id in criteria.certain_tag_ids else "possible"}
            for tag_id in sorted(criteria.tag_weights, key=lambda item: (-criteria.tag_weights[item], item))
            if tag_id in tag_names
        ],
        "required_categories": [category_names[item] for item in sorted(criteria.required_category_ids) if item in category_names],
        "preferred_categories": [category_names[item] for item in sorted(criteria.category_weights) if item in category_names],
        "ward": criteria.ward,
        "free_only": criteria.free_only,
        "paid_only": criteria.paid_only,
        "max_price_thousand_vnd": str(criteria.max_price) if criteria.max_price is not None else None,
        "price_range_thousand_vnd": [str(value) for value in criteria.price_range] if criteria.price_range else None,
        "similar_to_reference": criteria.similar_followup,
        "near_reference": criteria.nearby_followup,
    }


def format_price(place: Mapping[str, Any]) -> str | None:
    minimum = _price_value(place.get("min_price", place.get("Min_price")))
    maximum = _price_value(place.get("max_price", place.get("Max_price")))
    if minimum == Decimal(0) and maximum == Decimal(0):
        return "Miễn phí"
    if minimum is None:
        if maximum is None:
            return None
        return f"Tối đa {int(maximum * 1000):,} đ".replace(",", ".")
    if maximum is None:
        return f"Từ {int(minimum * 1000):,} đ".replace(",", ".")
    return f"{int(minimum * 1000):,} – {int(maximum * 1000):,} đ".replace(",", ".")


def recommendation_reason(
    place: Mapping[str, Any],
    criteria: SearchCriteria,
    *,
    category_catalogue: Mapping[str, Mapping[str, Any]] | None = None,
    broad_discovery: bool = False,
    personal_reference_names: Sequence[str] = (),
    journaled_place_ids: Sequence[str] = (),
) -> str:
    """Build a concise, source-grounded explanation without exposing tag labels."""
    evidence = place.get("_assistant_match_reasons") or place_match_reasons(place, criteria)
    description = str(place.get("description") or place.get("Description") or "").strip()
    matched_phrases = evidence.get("description_phrases", [])
    parts: list[str] = []
    sentences = re.split(r"(?<=[.!?])\s+|[\r\n]+", description)
    for sentence in sentences:
        sentence = sentence.strip().strip("•- ")
        normalized_sentence = normalize_text(sentence)
        if sentence and any(
            _contains_phrase(normalized_sentence, normalize_text(phrase))
            for phrase in matched_phrases
        ):
            excerpt = sentence.rstrip(" .!?;:")
            if len(excerpt) > 220:
                excerpt = excerpt[:217].rsplit(" ", 1)[0] + "…"
            parts.append(f"Phần giới thiệu cho biết {excerpt}")
            break

    category_ids = evidence.get("category_ids", [])
    if category_catalogue:
        for category_id in category_ids:
            category = category_catalogue.get(str(category_id), {})
            category_name = str(category.get("Name") or category.get("name") or "").strip()
            if category_name:
                parts.append(f"địa điểm thuộc nhóm {category_name}")
                break

    matched_tag_ids = {str(tag_id) for tag_id in evidence.get("tag_ids", [])}
    for tag in place.get("tags") or place.get("Tags") or []:
        if not isinstance(tag, Mapping):
            continue
        tag_id = str(tag.get("Tag_id") or tag.get("tag_id") or "")
        tag_description = str(tag.get("Description") or tag.get("description") or "").strip()
        tag_name = str(tag.get("Name") or tag.get("name") or "").strip()
        if tag_id not in matched_tag_ids or not tag_description:
            continue
        normalized_tag_description = normalize_text(tag_description)
        normalized_tag_name = normalize_text(tag_name)
        if normalized_tag_name and _contains_phrase(normalized_tag_description, normalized_tag_name):
            continue
        excerpt = re.split(r"(?<=[.!?])\s+|[\r\n]+", tag_description, maxsplit=1)[0].strip()
        if excerpt:
            excerpt = excerpt.rstrip(" .!?;:")
            if len(excerpt) > 180:
                excerpt = excerpt[:177].rsplit(" ", 1)[0] + "…"
            parts.append(f"thông tin đặc điểm ghi nhận {excerpt}")
            break

    place_id = str(place.get("place_id") or place.get("Place_id") or "")
    if place_id and place_id in {str(value) for value in journaled_place_ids}:
        parts.append("bạn từng ghi lại trải nghiệm tại địa điểm này trong nhật ký")
    elif (evidence.get("personal_tag_ids") or evidence.get("personal_category_ids")) and personal_reference_names:
        reference_names = ", ".join(
            list(dict.fromkeys(
                str(name).strip()
                for name in personal_reference_names
                if str(name).strip()
            ))[:2]
        )
        if reference_names:
            parts.append(f"có nét gần với trải nghiệm bạn ghi lại tại {reference_names}")
    elif evidence.get("personal_description_phrases"):
        parts.append("phần giới thiệu có điểm gần với sở thích bạn ghi trong nhật ký")

    matched_ward = evidence.get("ward")
    matched_price = evidence.get("price_conditions")
    if matched_ward and matched_price:
        price = format_price(place)
        parts.append(f"nằm ở {matched_ward} với mức giá được lưu là {price}")
    elif matched_ward:
        parts.append(f"nằm ở {matched_ward}, đúng khu vực bạn tìm")
    elif matched_price:
        price = format_price(place)
        if price:
            parts.append(f"mức giá được lưu là {price}, đáp ứng điều kiện chi phí bạn nêu")

    if parts:
        if len(parts) == 1:
            reason = f"{parts[0]}. Điều này liên quan đến mong muốn bạn nêu."
        else:
            reason = f"{'; '.join(parts[:3])}. Vì vậy, địa điểm này đáng để bạn cân nhắc."
        return reason if len(reason) <= 500 else reason[:497].rsplit(" ", 1)[0] + "…"

    if broad_discovery:
        category_name = str(place.get("category") or place.get("Category_name") or "").strip()
        if not category_name and category_catalogue:
            category_id = str(place.get("category_id") or place.get("Category_id") or "")
            category = category_catalogue.get(category_id, {})
            category_name = str(category.get("Name") or category.get("name") or "").strip()
        description_excerpt = next(
            (sentence.strip().strip("•- ") for sentence in sentences if sentence.strip()),
            "",
        )
        if len(description_excerpt) > 180:
            description_excerpt = description_excerpt[:177].rsplit(" ", 1)[0] + "…"
        if category_name and description_excerpt:
            return (
                f"Địa điểm thuộc nhóm {category_name}; phần giới thiệu ghi: “{description_excerpt}”. "
                "Đây là một hướng để bạn cân nhắc khám phá."
            )
        if category_name:
            return f"Dữ liệu xếp địa điểm vào nhóm {category_name}; phần mô tả hiện chưa có thêm chi tiết."
        if description_excerpt:
            return f"Phần giới thiệu ghi: “{description_excerpt}”. Dữ liệu chưa nêu thêm đặc điểm cụ thể."
        return "Địa điểm có trong bản đồ, nhưng dữ liệu hiện có chưa đủ để mô tả thêm."

    if evidence.get("tag_ids"):
        return (
            "Một đặc điểm đã lưu khớp với một phần yêu cầu của bạn, nhưng phần giới thiệu chưa nêu "
            "đủ thông tin để xác nhận hoạt động cụ thể."
        )

    return (
        "Địa điểm đáp ứng điều kiện tìm kiếm chính, nhưng dữ liệu mô tả hiện chưa đủ để nêu "
        "một hoạt động cụ thể."
    )


def build_place_cards(
    places: Sequence[Mapping[str, Any]],
    criteria: SearchCriteria,
    *,
    category_catalogue: Mapping[str, Mapping[str, Any]] | None = None,
    tag_limit: int = 3,
    broad_discovery: bool = False,
    personal_reference_names: Sequence[str] = (),
    journaled_place_ids: Sequence[str] = (),
) -> list[dict[str, Any]]:
    """Build card fields only from verified database place rows."""
    cards: list[dict[str, Any]] = []
    for place in places:
        place_id = str(place.get("place_id") or place.get("Place_id") or "").strip()
        name = str(place.get("name") or place.get("Name") or "").strip()
        if not place_id or not name:
            continue

        evidence = place.get("_assistant_match_reasons") or place_match_reasons(place, criteria)
        matched_tag_ids = {str(tag_id) for tag_id in evidence.get("tag_ids", [])}
        database_tags = place.get("tags") or place.get("Tags") or []
        tag_rows = [
            tag for tag in database_tags
            if isinstance(tag, Mapping)
            and (tag.get("Tag_id") or tag.get("tag_id"))
            and (tag.get("Name") or tag.get("name"))
        ]
        tag_rows.sort(
            key=lambda tag: (
                str(tag.get("Tag_id") or tag.get("tag_id")) not in matched_tag_ids,
                str(tag.get("Tag_id") or tag.get("tag_id")),
            )
        )
        tags = [
            {
                "tag_id": str(tag.get("Tag_id") or tag.get("tag_id")),
                "name": str(tag.get("Name") or tag.get("name")).strip(),
            }
            for tag in tag_rows[:max(0, tag_limit)]
        ]

        address = place.get("address", place.get("Address"))
        image_url = place.get("image_url", place.get("Image_url"))
        cards.append(
            {
                "place_id": place_id,
                "name": name,
                "address": str(address).strip() or None if address is not None else None,
                "image_url": str(image_url).strip() or None if image_url is not None else None,
                "tags": tags,
                "reason": recommendation_reason(
                    place,
                    criteria,
                    category_catalogue=category_catalogue,
                broad_discovery=broad_discovery,
                personal_reference_names=personal_reference_names,
                journaled_place_ids=journaled_place_ids,
                ),
            }
        )
    return cards


def compose_recommendation(
    places: Sequence[Mapping[str, Any]],
    criteria: SearchCriteria,
    *,
    relaxed_preferences: bool = False,
    category_catalogue: Mapping[str, Mapping[str, Any]] | None = None,
    broad_discovery: bool = False,
    user_message: str = "",
    personal_reference_names: Sequence[str] = (),
    journaled_place_ids: Sequence[str] = (),
) -> str:
    if not places:
        if broad_discovery:
            return "Mình chưa tìm thấy địa điểm phù hợp để gợi ý trong dữ liệu hiện có. Mình chưa thể xác nhận thêm lựa chọn khác từ hệ thống."
        if criteria.free_only:
            return "Mình chưa tìm thấy địa điểm nào được ghi rõ là miễn phí và phù hợp với yêu cầu. Giá chưa có thông tin không được tính là miễn phí. Bạn muốn nới lỏng sở thích nào trước?"
        if criteria.similar_followup:
            return "Mình chưa tìm thấy địa điểm tương tự trong dữ liệu hiện có. Bạn có muốn nới tiêu chí về đặc điểm hoặc danh mục không?"
        return "Mình chưa tìm thấy địa điểm phù hợp trong dữ liệu hiện có. Bạn có thể nới lỏng một sở thích hoặc cho mình biết thêm khu vực mong muốn."

    if broad_discovery:
        if relaxed_preferences:
            lead = "Dữ liệu chưa xác nhận rõ sở thích bạn mô tả, nhưng mình có vài hướng khám phá khác nhau để bạn cân nhắc:"
        else:
            normalized_message = normalize_text(user_message)
            if any(_contains_phrase(normalized_message, phrase) for phrase in ("moi me", "doi gio")):
                lead = "Muốn đổi gió thì mình có vài hướng khám phá khác nhau cho bạn đây:"
            elif any(_contains_phrase(normalized_message, phrase) for phrase in ("vui choi", "thu vi", "di choi")):
                lead = "Muốn tìm một trải nghiệm thú vị thì mình có vài lựa chọn khác nhau nè:"
            else:
                lead = "Mình chọn vài hướng khám phá khác nhau để bạn dễ cân nhắc:"
        suggestions = []
        for place in places:
            name = str(place.get("name") or place.get("Name") or "Địa điểm chưa có tên")
            reason = recommendation_reason(
                place,
                criteria,
                category_catalogue=category_catalogue,
                broad_discovery=True,
                personal_reference_names=personal_reference_names,
                journaled_place_ids=journaled_place_ids,
            )
            suggestions.append(f"{name}: {reason}")
        return f"{lead} {' '.join(suggestions)} Bạn nghiêng về hướng nào hơn?"

    suggestions = []
    for place in places:
        name = str(place.get("name") or place.get("Name") or "Địa điểm chưa có tên")
        reason = recommendation_reason(
            place,
            criteria,
            category_catalogue=category_catalogue,
            personal_reference_names=personal_reference_names,
            journaled_place_ids=journaled_place_ids,
        )
        suggestions.append(f"{name} đáng cân nhắc. {reason}")

    lead = (
        "Mình chưa thấy nơi nào khớp hết các sở thích, nhưng có vài lựa chọn đáp ứng điều kiện chính."
        if relaxed_preferences
        else "Mình nghĩ bạn có thể cân nhắc một vài địa điểm này."
    )
    return f"{lead} {' '.join(suggestions)}"

def validate_model_place_ids(
    content: str | None,
    allowed_place_ids: Iterable[str],
    fallback_place_ids: Iterable[str],
    *,
    limit: int = 3,
) -> list[str]:
    """Parse model JSON and return only IDs included in the database shortlist."""
    allowed = {str(place_id) for place_id in allowed_place_ids}
    fallback = []
    seen_fallback: set[str] = set()
    for raw_place_id in fallback_place_ids:
        place_id = str(raw_place_id)
        if place_id in allowed and place_id not in seen_fallback:
            fallback.append(place_id)
            seen_fallback.add(place_id)
    try:
        import json

        payload = json.loads(content or "")
        raw_ids = payload.get("place_ids") if isinstance(payload, dict) else None
        if not isinstance(raw_ids, list):
            return fallback[:limit]
        valid = list(dict.fromkeys(str(place_id) for place_id in raw_ids if str(place_id) in allowed))
        if not raw_ids:
            return []
        return valid[:limit] if valid else fallback[:limit]
    except (TypeError, ValueError):
        return fallback[:limit]


def place_mentions_from_history(
    history: Sequence[Mapping[str, Any]],
    place_name_index: Sequence[Mapping[str, Any]],
) -> list[str]:
    return find_place_mentions(latest_assistant_message(history), place_name_index)


def invalidate_search_reference_cache() -> None:
    global _search_reference_cache, _search_reference_cache_generation
    with _search_reference_cache_lock:
        _search_reference_cache = None
        _search_reference_cache_generation += 1


def fetch_search_reference_data(
    cursor: Any,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str], list[dict[str, Any]]]:
    global _search_reference_cache
    now = monotonic()
    with _search_reference_cache_lock:
        cached = _search_reference_cache
        if cached is not None and now - cached[0] < SEARCH_REFERENCE_CACHE_TTL_SECONDS:
            return (
                [dict(row) for row in cached[1]],
                [dict(row) for row in cached[2]],
                list(cached[3]),
                [dict(row) for row in cached[4]],
            )
        generation = _search_reference_cache_generation

    cursor.execute("SELECT Tag_id, Name, Tag_group, Description FROM Tag ORDER BY Tag_id")
    tags = [dict(row) for row in cursor.fetchall()]
    cursor.execute("SELECT Category_id, Name FROM Category ORDER BY Category_id")
    categories = [dict(row) for row in cursor.fetchall()]
    cursor.execute("SELECT DISTINCT Ward FROM Place WHERE Ward IS NOT NULL AND TRIM(Ward) <> ''")
    wards = [str(row["Ward"]) for row in cursor.fetchall() if row.get("Ward")]
    cursor.execute("SELECT Place_id AS place_id, Name AS name FROM Place ORDER BY Place_id")
    place_name_index = [dict(row) for row in cursor.fetchall()]
    reference_data = (tuple(tags), tuple(categories), tuple(wards), tuple(place_name_index))
    with _search_reference_cache_lock:
        if generation == _search_reference_cache_generation:
            _search_reference_cache = (monotonic(), *reference_data)
    return tags, categories, wards, place_name_index


def fetch_search_catalogue(cursor: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    tags, categories, wards, _ = fetch_search_reference_data(cursor)
    return tags, categories, wards


def fetch_place_name_index(cursor: Any) -> list[dict[str, Any]]:
    _, _, _, place_name_index = fetch_search_reference_data(cursor)
    return place_name_index


def fetch_place_by_id(cursor: Any, place_id: str) -> dict[str, Any] | None:
    cursor.execute(
        """
        SELECT p.Place_id AS place_id, p.Name AS name, p.Category_id AS category_id,
               c.Name AS category, p.Address AS address, p.Ward AS ward,
               p.Latitude AS latitude, p.Longitude AS longitude,
               p.Min_price AS min_price, p.Max_price AS max_price,
               p.Description AS description, p.Opening_days AS opening_days,
               p.Image_url AS image_url,
               p.Open_time AS open_time, p.Close_time AS close_time,
               p.Phone AS phone, p.Information_page AS information_page
        FROM Place AS p
        LEFT JOIN Category AS c ON c.Category_id = p.Category_id
        WHERE p.Place_id = %s
        LIMIT 1
        """,
        (place_id,),
    )
    place = cursor.fetchone()
    if place is None:
        return None
    attach_place_tags(cursor, [place])
    return place


def fetch_place_rows(cursor: Any, criteria: SearchCriteria) -> list[dict[str, Any]]:
    conditions = ["1 = 1"]
    params: list[Any] = []
    if criteria.free_only:
        conditions.append("p.Min_price = 0 AND p.Max_price = 0")
    if criteria.paid_only:
        conditions.append("p.Min_price > 0")
    if criteria.max_price is not None:
        conditions.append("p.Max_price IS NOT NULL AND p.Max_price <= %s")
        params.append(criteria.max_price)
    if criteria.price_range is not None:
        low, high = criteria.price_range
        conditions.append("p.Min_price IS NOT NULL AND p.Max_price IS NOT NULL AND p.Max_price >= %s AND p.Min_price <= %s")
        params.extend((low, high))
    if criteria.ward:
        conditions.append("p.Ward LIKE %s")
        params.append(f"%{criteria.ward}%")
    if criteria.required_category_ids:
        category_ids = sorted(criteria.required_category_ids)
        conditions.append(f"p.Category_id IN ({', '.join(['%s'] * len(category_ids))})")
        params.extend(category_ids)
    for tag_id in sorted(criteria.required_tag_ids):
        conditions.append(
            "EXISTS (SELECT 1 FROM Place_Tag AS required_pt "
            "WHERE required_pt.Place_id = p.Place_id AND required_pt.Tag_id = %s)"
        )
        params.append(tag_id)
    for tag_id in sorted(criteria.excluded_tag_ids):
        conditions.append(
            "NOT EXISTS (SELECT 1 FROM Place_Tag AS excluded_pt "
            "WHERE excluded_pt.Place_id = p.Place_id AND excluded_pt.Tag_id = %s)"
        )
        params.append(tag_id)

    cursor.execute(
        f"""
        SELECT p.Place_id AS place_id, p.Name AS name, p.Category_id AS category_id,
               c.Name AS category, p.Address AS address, p.Ward AS ward,
               p.Latitude AS latitude, p.Longitude AS longitude,
               p.Min_price AS min_price, p.Max_price AS max_price,
               p.Description AS description, p.Image_url AS image_url
        FROM Place AS p
        LEFT JOIN Category AS c ON c.Category_id = p.Category_id
        WHERE {' AND '.join(conditions)}
        ORDER BY p.Place_id
        LIMIT %s
        """,
        (*params, MAX_CANDIDATE_SCAN),
    )
    places = cursor.fetchall()
    attach_place_tags(cursor, places)
    return places


def fetch_places_by_ids(cursor: Any, place_ids: Sequence[str]) -> list[dict[str, Any]]:
    ids = list(dict.fromkeys(str(place_id) for place_id in place_ids if place_id))
    if not ids:
        return []
    placeholders = ", ".join(["%s"] * len(ids))
    cursor.execute(
        f"""
        SELECT p.Place_id AS place_id, p.Name AS name, p.Category_id AS category_id,
               c.Name AS category, p.Address AS address, p.Ward AS ward,
               p.Latitude AS latitude, p.Longitude AS longitude,
               p.Min_price AS min_price, p.Max_price AS max_price,
               p.Description AS description, p.Opening_days AS opening_days,
               p.Image_url AS image_url,
               p.Open_time AS open_time, p.Close_time AS close_time,
               p.Phone AS phone, p.Information_page AS information_page
        FROM Place AS p
        LEFT JOIN Category AS c ON c.Category_id = p.Category_id
        WHERE p.Place_id IN ({placeholders})
        """,
        tuple(ids),
    )
    places = cursor.fetchall()
    attach_place_tags(cursor, places)
    return places


def attach_place_tags(cursor: Any, places: list[dict[str, Any]]) -> None:
    for place in places:
        place["tags"] = []
    place_ids = [str(place.get("place_id") or place.get("Place_id")) for place in places]
    if not place_ids:
        return
    placeholders = ", ".join(["%s"] * len(place_ids))
    cursor.execute(
        f"""
        SELECT pt.Place_id AS place_id, t.Tag_id AS tag_id, t.Name AS name,
               t.Tag_group AS tag_group, t.Description AS description
        FROM Place_Tag AS pt
        JOIN Tag AS t ON t.Tag_id = pt.Tag_id
        WHERE pt.Place_id IN ({placeholders})
        ORDER BY pt.Place_id, t.Tag_id
        """,
        tuple(place_ids),
    )
    place_by_id = {str(place.get("place_id") or place.get("Place_id")): place for place in places}
    for row in cursor.fetchall():
        place = place_by_id.get(str(row["place_id"]))
        if place is not None:
            place["tags"].append(
                {
                    "Tag_id": row["tag_id"],
                    "Name": row["name"],
                    "Tag_group": row["tag_group"],
                    "Description": row["description"],
                }
            )


def fetch_event_context(
    cursor: Any,
    message: str,
    *,
    place_ids: Sequence[str] = (),
    ward: str | None = None,
    criteria: SearchCriteria | None = None,
) -> list[dict[str, Any]]:
    """Read a bounded set of matching events and their existing schedules."""
    conditions = []
    params: list[Any] = []
    ids = list(dict.fromkeys(str(place_id) for place_id in place_ids if place_id))
    if ids:
        placeholders = ", ".join(["%s"] * len(ids))
        conditions.append(f"e.Place_id IN ({placeholders})")
        params.extend(ids)
    if ward:
        conditions.append("p.Ward LIKE %s")
        params.append(f"%{ward}%")
    if criteria:
        if criteria.free_only:
            conditions.append("e.Min_price = 0 AND e.Max_price = 0")
        if criteria.paid_only:
            conditions.append("e.Min_price > 0")
        if criteria.max_price is not None:
            conditions.append("e.Max_price IS NOT NULL AND e.Max_price <= %s")
            params.append(criteria.max_price)
        if criteria.price_range is not None:
            low, high = criteria.price_range
            conditions.append(
                "e.Min_price IS NOT NULL AND e.Max_price IS NOT NULL "
                "AND e.Max_price >= %s AND e.Min_price <= %s"
            )
            params.extend((low, high))

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    cursor.execute(
        f"""
        SELECT e.Event_id AS event_id, e.Place_id AS place_id,
               e.Name AS name, e.Event_type AS event_type,
               e.Description AS description, e.Registration_url AS registration_url,
               e.Min_price AS min_price, e.Max_price AS max_price,
               p.Name AS place_name, p.Address AS address, p.Ward AS ward
        FROM Event AS e
        LEFT JOIN Place AS p ON p.Place_id = e.Place_id
        {where_clause}
        ORDER BY e.Event_id
        LIMIT %s
        """,
        (*params, MAX_ASSISTANT_EVENT_SCAN),
    )
    events = cursor.fetchall()
    if not events:
        return []

    event_ids = [str(event.get("event_id")) for event in events if event.get("event_id")]
    schedules_by_event: dict[str, list[dict[str, Any]]] = {event_id: [] for event_id in event_ids}
    if event_ids:
        placeholders = ", ".join(["%s"] * len(event_ids))
        cursor.execute(
            f"""
            SELECT Schedule_id AS schedule_id, Event_id AS event_id,
                   Day_of_week AS day_of_week, Start_time AS start_time,
                   End_time AS end_time, Start_date AS start_date, End_date AS end_date
            FROM Event_Schedule
            WHERE Event_id IN ({placeholders})
            ORDER BY Event_id, Schedule_id
            LIMIT %s
            """,
            (*event_ids, MAX_ASSISTANT_EVENT_SCHEDULES),
        )
        for schedule in cursor.fetchall():
            schedules_by_event.setdefault(str(schedule.get("event_id")), []).append(schedule)

    for event in events:
        event["schedules"] = schedules_by_event.get(str(event.get("event_id")), [])

    terms = [
        term for term in normalize_text(message).split()
        if len(term) >= 3 and term not in STOP_WORDS
        and term not in {"su", "kien", "le", "hoi", "hoat", "dong", "van", "hoa", "lich"}
    ]
    if terms and not ids:
        def event_score(event: Mapping[str, Any]) -> int:
            searchable = normalize_text(" ".join(
                str(event.get(key) or "")
                for key in ("name", "event_type", "description", "place_name", "ward")
            ))
            return sum(_contains_phrase(searchable, term) for term in terms)

        events = [event for event in events if event_score(event) > 0]
        events.sort(key=lambda event: (-event_score(event), str(event.get("event_id") or "")))
    else:
        events.sort(key=lambda event: str(event.get("event_id") or ""))
    return events[:MAX_ASSISTANT_EVENT_RESULTS]
