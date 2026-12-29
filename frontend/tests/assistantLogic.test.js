import test from "node:test";
import assert from "node:assert/strict";
import {
  clearAssistantMessages,
  createAssistantFocusRequest,
  createAssistantFocusRequestForPlaces,
  findFirstMappablePlace,
  isNewAssistantFocusRequest,
  normalizeAssistantResponse,
  normalizeSavedAssistantMessages,
  restoreAssistantMessages,
  saveAssistantMessages,
  shouldAutoFocusAssistantResponse,
} from "../src/utils/assistantLogic.js";

class MemoryStorage {
  constructor() {
    this.values = new Map();
  }

  getItem(key) {
    return this.values.has(key) ? this.values.get(key) : null;
  }

  setItem(key, value) {
    this.values.set(key, String(value));
  }

  removeItem(key) {
    this.values.delete(key);
  }
}

const card = (placeId, extras = {}) => ({
  place_id: placeId,
  name: `Địa điểm ${placeId}`,
  address: null,
  image_url: null,
  tags: [],
  reason: "Phù hợp với yêu cầu.",
  ...extras,
});
test("normalizes the new API response and keeps card order", () => {
  const response = normalizeAssistantResponse({
    answer: "  Đây là gợi ý.  ",
    places: [card("P3"), card("P1"), card("P2")],
  });

  assert.equal(response.answer, "Đây là gợi ý.");
  assert.deepEqual(response.places.map((place) => place.place_id), ["P3", "P1", "P2"]);
});

test("normalizes the legacy API response containing only answer", () => {
  assert.deepEqual(normalizeAssistantResponse({ answer: "Câu trả lời cũ." }), {
    answer: "Câu trả lời cũ.",
    places: [],
  });
});

test("uses an empty places array when places is missing, null, or not an array", () => {
  for (const places of [undefined, null, "P1", { place_id: "P1" }]) {
    const response = normalizeAssistantResponse({ answer: "Có kết quả.", places });
    assert.deepEqual(response.places, []);
  }
});

test("rejects a response without a non-empty string answer", () => {
  for (const response of [null, [], {}, { answer: "" }, { answer: "   " }, { answer: 42 }]) {
    assert.equal(normalizeAssistantResponse(response), null);
  }
});

test("filters invalid cards without reordering valid cards and caps displayed tags", () => {
  const response = normalizeAssistantResponse({
    answer: "Gợi ý.",
    places: [
      card("P2", { tags: [{ name: "Nghệ thuật" }, { name: "Truyền thống" }, { name: "Thủ công" }, { name: "Lịch sử" }] }),
      { place_id: "P-missing-name" },
      card("P1"),
    ],
  });

  assert.deepEqual(response.places.map((place) => place.place_id), ["P2", "P1"]);
  assert.deepEqual(response.places[0].tags.map((tag) => tag.name), ["Nghệ thuật", "Truyền thống", "Thủ công"]);
});

test("saves and restores assistant messages with places through a storage adapter", () => {
  const storage = new MemoryStorage();
  const messages = [
    { role: "user", content: "Tìm nơi phù hợp.", id: "u1" },
    { role: "assistant", content: "Bạn có thể cân nhắc nơi này.", id: "a1", places: [card("P8")] },
  ];

  saveAssistantMessages(storage, "chat", messages);
  const restored = restoreAssistantMessages(storage, "chat");

  assert.equal(restored.length, 2);
  assert.equal(restored[1].places[0].place_id, "P8");
});

test("restores older assistant messages that only contain answer text", () => {
  const restored = normalizeSavedAssistantMessages([
    { role: "assistant", content: "Câu trả lời trước đây." },
  ]);

  assert.deepEqual(restored[0].places, []);
});

test("returns an empty history for malformed storage data and reports parse errors", () => {
  const storage = new MemoryStorage();
  storage.setItem("chat", "not-json");
  const errors = [];

  assert.deepEqual(restoreAssistantMessages(storage, "chat", 24, (error) => errors.push(error)), []);
  assert.equal(errors.length, 1);
  assert.deepEqual(normalizeSavedAssistantMessages({ messages: [] }), []);
});

test("drops invalid history messages and retains valid messages in order", () => {
  const restored = normalizeSavedAssistantMessages([
    null,
    { role: "system", content: "not a chat message" },
    { role: "user", content: 5 },
    { role: "user", content: "Câu hỏi." },
    { role: "assistant", content: "Trả lời." },
  ]);

  assert.deepEqual(restored.map((message) => message.content), ["Câu hỏi.", "Trả lời."]);
  assert.deepEqual(restored[1].places, []);
});

test("saves only the configured number of latest messages and clears empty history", () => {
  const storage = new MemoryStorage();
  const messages = Array.from({ length: 5 }, (_, index) => ({ role: "user", content: String(index) }));

  saveAssistantMessages(storage, "chat", messages, 3);
  assert.deepEqual(restoreAssistantMessages(storage, "chat").map((message) => message.content), ["2", "3", "4"]);
  clearAssistantMessages(storage, "chat");
  assert.equal(storage.getItem("chat"), null);
});

test("finds the first mappable recommendation without changing the original order", () => {
  const recommendations = [card("P1"), card("P2"), card("P3")];
  const originalOrder = recommendations.map((place) => place.place_id);

  assert.equal(findFirstMappablePlace(recommendations, new Set(["P2", "P3"])).place_id, "P2");
  assert.deepEqual(recommendations.map((place) => place.place_id), originalOrder);
});

test("skips recommendations without valid coordinates and selects the next mappable place", () => {
  const recommendations = [card("no-coordinates"), card("P2")];
  const request = createAssistantFocusRequestForPlaces(recommendations, new Set(["P2"]), 4);

  assert.deepEqual(request, { requestId: 4, placeId: "P2" });
});

test("does not create a focus request when no recommendation has valid coordinates", () => {
  assert.equal(createAssistantFocusRequestForPlaces([card("P1")], new Set(), 1), null);
  assert.equal(createAssistantFocusRequestForPlaces([], new Set(["P1"]), 1), null);
});

test("creates one valid request per new response and rejects a repeated requestId", () => {
  const first = createAssistantFocusRequestForPlaces([card("P1")], new Set(["P1"]), 1);
  const second = createAssistantFocusRequestForPlaces([card("P2")], new Set(["P2"]), 2);

  assert.equal(isNewAssistantFocusRequest(first, null), true);
  assert.equal(isNewAssistantFocusRequest(first, first.requestId), false);
  assert.equal(isNewAssistantFocusRequest(second, first.requestId), true);
  assert.equal(createAssistantFocusRequest("P3", 0), null);
});

test("restoring saved cards does not itself create a map focus request", () => {
  const restored = normalizeSavedAssistantMessages([
    { role: "assistant", content: "Địa điểm đã đề xuất.", places: [card("P1")] },
  ]);

  assert.equal(restored[0].places[0].place_id, "P1");
  assert.equal(createAssistantFocusRequestForPlaces([], new Set(["P1"]), 1), null);
});

test("allows auto-focus when a new response arrives while the chatbot is open", () => {
  assert.equal(shouldAutoFocusAssistantResponse({
    isChatOpen: true,
    responseReceivedNow: true,
    places: [card("P1")],
  }), true);
});

test("does not auto-focus a response that arrives after the chatbot is closed", () => {
  assert.equal(shouldAutoFocusAssistantResponse({
    isChatOpen: false,
    responseReceivedNow: true,
    places: [card("P1")],
  }), false);
});

test("does not auto-focus a response that arrives after the chatbot is minimized", () => {
  assert.equal(shouldAutoFocusAssistantResponse({
    isChatOpen: false,
    responseReceivedNow: true,
    places: [card("P1")],
  }), false);
});

test("opening restored history does not replay a response focus callback", () => {
  const restored = normalizeSavedAssistantMessages([
    { role: "assistant", content: "Đã lưu.", places: [card("P1")] },
  ]);
  assert.equal(restored[0].places[0].place_id, "P1");
  assert.equal(shouldAutoFocusAssistantResponse({
    isChatOpen: true,
    responseReceivedNow: false,
    places: restored[0].places,
  }), false);
  assert.equal(shouldAutoFocusAssistantResponse({
    isChatOpen: true,
    responseReceivedNow: true,
    places: [],
  }), false);
});
