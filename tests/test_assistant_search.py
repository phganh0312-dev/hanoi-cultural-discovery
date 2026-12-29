from decimal import Decimal

from app.services.assistant_search import (
    SearchCriteria,
    build_place_cards,
    compose_recommendation,
    diversify_place_candidates,
    fetch_event_context,
    find_place_mentions,
    has_broad_discovery_intent,
    followup_requires_reference,
    has_discovery_intent,
    has_coordinates,
    is_followup_message,
    parse_search_criteria,
    place_match_reasons,
    rank_places,
    validate_model_place_ids,
)


TAGS = [
    {"Tag_id": "T0002", "Name": "Văn hóa", "Tag_group": "Chủ đề"},
    {"Tag_id": "T0007", "Name": "Yên tĩnh", "Tag_group": "Không khí"},
    {"Tag_id": "T0022", "Name": "Truyền thống", "Tag_group": "Đặc trưng"},
    {"Tag_id": "T0050", "Name": "Sôi động", "Tag_group": "Không khí"},
    {"Tag_id": "T0051", "Name": "Nhộn nhịp", "Tag_group": "Không khí"},
    {"Tag_id": "T0053", "Name": "Náo nhiệt", "Tag_group": "Không khí"},
    {"Tag_id": "T0054", "Name": "Chill", "Tag_group": "Cảm nhận"},
]
CATEGORIES = [
    {"Category_id": "C005", "Name": "Không gian văn hóa"},
    {"Category_id": "C006", "Name": "Nghề truyền thống"},
]


def place(place_id, tags=(), **overrides):
    result = {
        "place_id": place_id,
        "name": f"Địa điểm {place_id}",
        "category_id": "C005",
        "category": "Không gian văn hóa",
        "address": "Hà Nội",
        "ward": "Ba Đình",
        "description": "Không gian văn hóa và trải nghiệm truyền thống.",
        "min_price": Decimal("20"),
        "max_price": Decimal("50"),
        "tags": [{"Tag_id": tag_id, "Name": next(tag["Name"] for tag in TAGS if tag["Tag_id"] == tag_id)} for tag_id in tags],
    }
    result.update(overrides)
    return result


def test_vietnamese_accented_phrase_matches_existing_tags():
    criteria = parse_search_criteria(
        "T muốn tìm nơi yên tĩnh, văn hóa truyền thống",
        TAGS,
        CATEGORIES,
    )

    assert criteria.certain_tag_ids == {"T0002", "T0007", "T0022"}
    assert criteria.search_requested


def test_unaccented_vietnamese_and_alias_match_existing_tag():
    criteria = parse_search_criteria("Tim noi it on va truyen thong", TAGS, CATEGORIES)

    assert "T0007" in criteria.certain_tag_ids
    assert "T0022" in criteria.certain_tag_ids


def test_discovery_intent_is_distinct_from_a_place_detail_question():
    assert has_discovery_intent("Gợi ý địa điểm yên tĩnh")
    assert not has_discovery_intent("Văn Miếu có miễn phí không?")
    assert not has_discovery_intent("Văn Miếu có gì thú vị?")


def test_natural_broad_requests_are_discovery_intent_not_unclear_text():
    requests = (
        "T muốn một địa điểm vui chơi cho thú vị.",
        "Gợi ý cho t một nơi mới mẻ đi.",
        "Muốn đi đâu đó chill.",
    )

    for request in requests:
        assert has_broad_discovery_intent(request)
        assert parse_search_criteria(request, TAGS, CATEGORIES).search_requested


def test_other_place_followup_phrases_are_recognized():
    for request in (
        "Có địa điểm nào khác không?",
        "Còn nơi nào mới mẻ hơn không?",
        "Có chỗ nào khác nữa không?",
    ):
        assert is_followup_message(request)
        assert parse_search_criteria(request, TAGS, CATEGORIES).other_followup


def test_broad_discovery_candidates_are_diversified_by_category_and_tags():
    source = [
        place("a1", tags=("T0007",), category_id="C1", category="Di tích"),
        place("a2", tags=("T0002",), category_id="C1", category="Di tích"),
        place("b1", tags=("T0007",), category_id="C2", category="Làng nghề"),
        place("c1", tags=("T0050",), category_id="C3", category="Nghệ thuật"),
    ]

    candidates = diversify_place_candidates(source, limit=3)

    assert candidates[0]["place_id"] == "a1"
    assert {item["place_id"] for item in candidates} == {"a1", "b1", "c1"}
    assert len({item["category_id"] for item in candidates}) == 3


def test_broad_discovery_answer_uses_database_facts_and_distinct_options():
    first = place(
        "P001",
        tags=(),
        category_id="C001",
        category="Di tích",
        description="Lưu giữ dấu tích lịch sử của Hà Nội.",
    )
    second = place(
        "P002",
        tags=(),
        category_id="C002",
        category="Nghề truyền thống",
        description="Giới thiệu quy trình làm sản phẩm thủ công.",
    )

    answer = compose_recommendation(
        [first, second],
        SearchCriteria(),
        broad_discovery=True,
        user_message="Gợi ý cho t một nơi mới mẻ đi.",
    )

    assert "hướng khám phá khác nhau" in answer
    assert first["name"] in answer and second["name"] in answer
    assert "Di tích" in answer and "Nghề truyền thống" in answer
    assert "Lưu giữ dấu tích lịch sử" in answer
    assert "ít phổ biến" not in answer
    assert "tag" not in answer.casefold()


def test_multiple_preferences_keep_separate_tag_and_category_criteria():
    criteria = parse_search_criteria(
        "Chỉ tìm nghề truyền thống, nơi sôi động và náo nhiệt",
        TAGS,
        CATEGORIES,
    )

    assert "C006" in criteria.required_category_ids
    assert {"T0022", "T0050", "T0053"}.issubset(criteria.certain_tag_ids)
    assert criteria.required_tag_ids == set()


def test_category_and_ward_match_database_labels_with_prefixes():
    criteria = parse_search_criteria(
        "Chỉ tìm bảo tàng ở Ba Đình",
        TAGS,
        [{"Category_id": "C007", "Name": "Bảo tàng"}],
        ["Phường Ba Đình"],
    )

    assert criteria.required_category_ids == {"C007"}
    assert criteria.ward == "Phường Ba Đình"


def test_explicitly_required_tag_is_separate_from_preferences():
    criteria = parse_search_criteria("Bắt buộc phải là một nơi yên tĩnh", TAGS, CATEGORIES)

    assert "T0007" in criteria.required_tag_ids
    assert "T0007" in criteria.certain_tag_ids


def test_alias_is_ignored_when_target_tag_is_missing_from_database():
    catalogue_without_quiet = [tag for tag in TAGS if tag["Tag_id"] != "T0007"]
    criteria = parse_search_criteria("Tìm nơi ít ồn", catalogue_without_quiet, CATEGORIES)

    assert "T0007" not in criteria.tag_weights
    assert criteria.possible_tag_ids == set()


def test_free_price_requires_zero_minimum_and_maximum():
    criteria = parse_search_criteria("Có chỗ nào miễn phí không?", TAGS, CATEGORIES)
    results, relaxed = rank_places(
        [
            place("free", min_price=Decimal("0"), max_price=Decimal("0")),
            place("paid", min_price=Decimal("10"), max_price=Decimal("20")),
        ],
        criteria,
    )

    assert criteria.free_only
    assert [item["place_id"] for item in results] == ["free"]
    assert not relaxed


def test_null_price_is_unknown_and_not_free():
    criteria = parse_search_criteria("Tìm nơi miễn phí", TAGS, CATEGORIES)
    results, _ = rank_places(
        [place("unknown", min_price=None, max_price=None)],
        criteria,
    )

    assert results == []


def test_explicit_no_fee_phrase_is_free_and_not_free_phrase_is_paid():
    no_fee = parse_search_criteria("Chỗ nào không có phí?", TAGS, CATEGORIES)
    not_free = parse_search_criteria("Tìm nơi không miễn phí", TAGS, CATEGORIES)

    assert no_fee.free_only
    assert not not_free.free_only
    assert not_free.paid_only


def test_soft_preferences_allow_partial_match_and_rank_more_matches_first():
    criteria = parse_search_criteria("Yên tĩnh và văn hóa truyền thống", TAGS, CATEGORIES)
    results, relaxed = rank_places(
        [
            place("one", tags=("T0007",)),
            place("two", tags=("T0007", "T0002", "T0022")),
        ],
        criteria,
    )

    assert [item["place_id"] for item in results] == ["two", "one"]
    assert not relaxed


def test_direct_tag_match_ranks_before_description_only_match():
    criteria = SearchCriteria(
        tag_weights={"T0022": 4},
        certain_tag_ids={"T0022"},
        text_phrases=["truyen thong"],
    )
    direct_tag = place("direct", tags=("T0022",), description="Mot noi yen lang.")
    description_only = place("description", tags=(), description="Khong gian truyen thong.")

    results, _ = rank_places([description_only, direct_tag], criteria)

    assert [item["place_id"] for item in results] == ["direct", "description"]
    assert results[0]["_assistant_match_reasons"]["tag_ids"] == ["T0022"]
    assert results[1]["_assistant_match_reasons"]["tag_ids"] == []
    assert results[1]["_assistant_match_reasons"]["description_phrases"] == ["truyen thong"]


def test_place_matching_tag_and_description_reports_both_sources():
    criteria = SearchCriteria(
        tag_weights={"T0002": 4},
        certain_tag_ids={"T0002"},
        text_phrases=["truyen thong"],
    )
    matching = place("mixed", tags=("T0002",), description="Khong gian truyen thong.")
    results, _ = rank_places([matching], criteria)
    answer = compose_recommendation(results, criteria)

    assert results[0]["_assistant_match_reasons"]["tag_ids"] == ["T0002"]
    assert results[0]["_assistant_match_reasons"]["description_phrases"] == ["truyen thong"]
    assert "Khong gian truyen thong" in answer
    assert "Văn hóa" not in answer
    assert "tag " not in answer.casefold()


def test_p0023_style_result_does_not_gain_a_description_based_tag():
    criteria = SearchCriteria(
        tag_weights={"T0007": 4, "T0002": 4, "T0022": 4},
        certain_tag_ids={"T0007", "T0002", "T0022"},
        text_phrases=["truyen thong"],
    )
    viet_phu = place("P0023", tags=("T0007",), description="Khong gian van hoa truyen thong.")
    results, _ = rank_places([viet_phu], criteria)
    answer = compose_recommendation(results, criteria)

    assert results[0]["_assistant_match_reasons"]["tag_ids"] == ["T0007"]
    assert results[0]["_assistant_match_reasons"]["description_phrases"] == ["truyen thong"]
    assert "Khong gian van hoa truyen thong" in answer
    assert "Yên tĩnh" not in answer
    assert "Truyền thống" not in answer


def test_multiple_direct_tag_matches_rank_before_description_matches():
    criteria = SearchCriteria(
        tag_weights={"T0002": 4, "T0022": 4},
        certain_tag_ids={"T0002", "T0022"},
        text_phrases=["van hoa", "truyen thong"],
    )
    two_tags = place("two-tags", tags=("T0002", "T0022"), description="Khong gian yen lang.")
    one_tag_plus_description = place(
        "one-tag",
        tags=("T0022",),
        description="Van hoa va truyen thong.",
    )
    description_only = place("description", tags=(), description="Van hoa va truyen thong.")

    results, _ = rank_places([description_only, one_tag_plus_description, two_tags], criteria)

    assert [item["place_id"] for item in results] == ["two-tags", "one-tag", "description"]


def test_description_only_match_is_explained_without_claiming_a_tag():
    criteria = SearchCriteria(tag_weights={"T0022": 4}, text_phrases=["truyen thong"])
    description_only = place("description", tags=(), description="Khong gian truyen thong.")
    evidence = place_match_reasons(description_only, criteria)
    results, _ = rank_places([description_only], criteria)
    answer = compose_recommendation(results, criteria)

    assert evidence["tag_ids"] == []
    assert evidence["description_phrases"] == ["truyen thong"]
    assert "Khong gian truyen thong" in answer
    assert "Truyền thống" not in answer


def test_category_area_and_free_price_are_reported_as_separate_evidence():
    criteria = SearchCriteria(
        category_weights={"C006": 4},
        required_category_ids={"C006"},
        ward="Ba Đình",
        free_only=True,
    )
    matching = place(
        "verified-free",
        tags=(),
        category_id="C006",
        category="Nghề truyền thống",
        ward="Ba Đình",
        min_price=Decimal("0"),
        max_price=Decimal("0"),
    )
    categories = {"C006": {"Category_id": "C006", "Name": "Nghề truyền thống"}}

    results, _ = rank_places([matching], criteria)
    answer = compose_recommendation(
        results,
        criteria,
        category_catalogue=categories,
    )

    assert results[0]["_assistant_match_reasons"]["category_ids"] == ["C006"]
    assert results[0]["_assistant_match_reasons"]["ward"] == "Ba Đình"
    assert results[0]["_assistant_match_reasons"]["price_conditions"] == {"free_only": True}
    assert "Nghề truyền thống" in answer
    assert "Ba Đình" in answer
    assert "Miễn phí" in answer


def test_null_price_is_not_explained_as_free():
    criteria = parse_search_criteria("Tìm nơi miễn phí", TAGS, CATEGORIES)
    unknown_price = place("unknown", min_price=None, max_price=None)

    results, _ = rank_places([unknown_price], criteria)
    answer = compose_recommendation(results, criteria)

    assert results == []
    assert "Giá chưa có thông tin không được tính là miễn phí." in answer


def test_no_matches_without_hard_constraints_returns_no_places():
    criteria = parse_search_criteria("Tìm nơi yên tĩnh", TAGS, CATEGORIES)
    results, relaxed = rank_places([place("lively", tags=("T0050",))], criteria)

    assert results == []
    assert not relaxed


def test_place_without_tags_does_not_receive_invented_tag_match():
    criteria = parse_search_criteria("Yên tĩnh", TAGS, CATEGORIES)
    results, _ = rank_places([place("untagged", tags=())], criteria)

    assert results == []


def test_followup_reference_can_be_resolved_from_assistant_place_name():
    criteria = parse_search_criteria("Có chỗ nào tương tự không?", TAGS, CATEGORIES)
    history_answer = "Mình gợi ý Nhà hát Cải Lương Hà Nội."
    index = [{"place_id": "P001", "name": "Nhà hát Cải Lương Hà Nội"}]

    assert is_followup_message("Có chỗ nào tương tự không?")
    assert find_place_mentions(history_answer, index) == ["P001"]
    assert not followup_requires_reference(criteria, 1)
    assert followup_requires_reference(criteria, 0)


def test_nearby_followup_without_one_reference_requires_clarification():
    criteria = parse_search_criteria("Có chỗ nào gần hơn không?", TAGS, CATEGORIES)

    assert criteria.nearby_followup
    assert followup_requires_reference(criteria, 0)
    assert followup_requires_reference(criteria, 2)
    assert not followup_requires_reference(criteria, 1)


def test_nearby_followup_ranks_by_database_coordinates():
    criteria = parse_search_criteria("Có chỗ nào gần hơn không?", TAGS, CATEGORIES)
    criteria.nearby_followup = True
    reference = place("reference", latitude=21.0, longitude=105.8)
    farther = place("farther", latitude=21.05, longitude=105.8)
    closer = place("closer", latitude=21.001, longitude=105.8)
    results, _ = rank_places([farther, closer], criteria, reference_places=[reference])

    assert [item["place_id"] for item in results] == ["closer", "farther"]
    assert has_coordinates(reference)
    assert not has_coordinates(place("no-coordinates"))


def test_model_place_ids_are_restricted_to_shortlisted_database_ids():
    selected = validate_model_place_ids(
        '{"place_ids":["P001","FAKE","P002"]}',
        ["P001", "P002"],
        ["P002"],
    )

    assert selected == ["P001", "P002"]


def test_model_place_ids_keep_model_order_remove_duplicates_and_invalid_ids():
    selected = validate_model_place_ids(
        '{"place_ids":["P003","MISSING","P001","P003","P002"]}',
        ["P001", "P002", "P003"],
        ["P001", "P002", "P003"],
    )

    assert selected == ["P003", "P001", "P002"]


def test_invalid_model_ids_keep_existing_shortlist_fallback():
    selected = validate_model_place_ids(
        '{"place_ids":["MISSING","P999"]}',
        ["P001", "P002"],
        ["P002", "P001"],
    )

    assert selected == ["P002", "P001"]


def test_place_cards_use_database_fields_and_allow_nullable_address_and_image():
    criteria = SearchCriteria(tag_weights={"T0007": 4}, certain_tag_ids={"T0007"})
    source = place(
        "P001",
        tags=("T0002", "T0007", "T0022", "T0050"),
        address=None,
        image_url=None,
    )
    source["tags"] = [
        {"Tag_id": "T0002", "Name": "Văn hóa"},
        {
            "Tag_id": "T0007",
            "Name": "Yên tĩnh",
            "Description": "Không gian yên ả, phù hợp để chậm rãi quan sát.",
        },
        {"Tag_id": "T0022", "Name": "Truyền thống"},
        {"Tag_id": "T0050", "Name": "Sôi động"},
    ]

    cards = build_place_cards([source], criteria)

    assert cards[0]["place_id"] == "P001"
    assert cards[0]["name"] == source["name"]
    assert cards[0]["address"] is None
    assert cards[0]["image_url"] is None
    assert [tag["tag_id"] for tag in cards[0]["tags"]] == ["T0007", "T0002", "T0022"]
    assert "Không gian yên ả" in cards[0]["reason"]
    assert "Yên tĩnh" not in cards[0]["reason"]
    assert "Truyền thống" not in cards[0]["reason"]

    answer = compose_recommendation([source], criteria)
    assert "Yên tĩnh" not in answer
    assert "Không gian yên ả" in answer


def test_place_card_has_no_tags_when_database_has_none():
    cards = build_place_cards([place("untagged", tags=())], SearchCriteria())

    assert cards[0]["tags"] == []


def test_place_card_explains_when_personal_journal_informed_the_recommendation():
    criteria = SearchCriteria(
        tag_weights={"T0007": 1},
        personal_tag_ids={"T0007"},
    )
    source = place("P001", tags=("T0007",))

    cards = build_place_cards(
        [source],
        criteria,
        personal_reference_names=["Văn Miếu - Quốc Tử Giám"],
    )

    assert "trải nghiệm bạn ghi lại tại Văn Miếu - Quốc Tử Giám" in cards[0]["reason"]


def test_event_context_reads_event_and_schedule_tables_without_writes():
    class FakeCursor:
        def __init__(self):
            self.queries = []
            self.rows = []

        def execute(self, query, params=()):
            self.queries.append((query, params))
            if "FROM Event AS e" in query:
                self.rows = [
                    {
                        "event_id": "E001",
                        "place_id": "P001",
                        "name": "Triển lãm nghệ thuật",
                        "event_type": "Triển lãm",
                        "description": "Giới thiệu tác phẩm nghệ thuật.",
                        "registration_url": None,
                        "min_price": None,
                        "max_price": None,
                        "place_name": "Nhà triển lãm",
                        "address": None,
                        "ward": "Ba Đình",
                    }
                ]
            else:
                self.rows = [
                    {
                        "event_id": "E001",
                        "day_of_week": "Saturday",
                        "start_time": "09:00",
                        "end_time": "17:00",
                        "start_date": None,
                        "end_date": None,
                    }
                ]

        def fetchall(self):
            return self.rows

    cursor = FakeCursor()
    events = fetch_event_context(cursor, "Có triển lãm nào không?")

    assert [event["event_id"] for event in events] == ["E001"]
    assert events[0]["schedules"][0]["day_of_week"] == "Saturday"
    assert len(cursor.queries) == 2
    assert "FROM Event AS e" in cursor.queries[0][0]
    assert "FROM Event_Schedule" in cursor.queries[1][0]
    assert all(query.lstrip().startswith("SELECT") for query, _ in cursor.queries)


def test_price_cap_and_range_parse_in_thousands_of_vnd():
    cap = parse_search_criteria("Tìm nơi tối đa 100k", TAGS, CATEGORIES)
    budget_range = parse_search_criteria("Từ 50k đến 100k", TAGS, CATEGORIES)
    formatted_vnd = parse_search_criteria("Địa điểm dưới 100.000đ", TAGS, CATEGORIES)
    hyphenated_range = parse_search_criteria("Giá 50k-100k", TAGS, CATEGORIES)

    assert cap.max_price == Decimal("100")
    assert budget_range.price_range == (Decimal("50"), Decimal("100"))
    assert formatted_vnd.max_price == Decimal("100")
    assert hyphenated_range.price_range == (Decimal("50"), Decimal("100"))
