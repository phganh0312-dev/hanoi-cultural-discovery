export const MAX_SAVED_ASSISTANT_MESSAGES = 24;

function normalizeAssistantPlace(place) {
  if (!place || typeof place !== "object" || Array.isArray(place)) return null;

  const placeId = typeof place.place_id === "string" || typeof place.place_id === "number"
    ? String(place.place_id).trim()
    : "";
  const name = typeof place.name === "string" ? place.name.trim() : "";
  if (!placeId || !name) return null;

  const tags = Array.isArray(place.tags)
    ? place.tags
      .filter((tag) => tag && typeof tag === "object" && !Array.isArray(tag))
      .map((tag) => ({
        tag_id: typeof tag.tag_id === "string" || typeof tag.tag_id === "number"
          ? String(tag.tag_id).trim()
          : "",
        name: typeof tag.name === "string" ? tag.name.trim() : "",
      }))
      .filter((tag) => tag.name)
      .slice(0, 3)
    : [];

  return {
    place_id: placeId,
    name,
    address: typeof place.address === "string" && place.address.trim()
      ? place.address.trim()
      : null,
    image_url: typeof place.image_url === "string" && place.image_url.trim()
      ? place.image_url.trim()
      : null,
    tags,
    reason: typeof place.reason === "string" ? place.reason.trim() : "",
  };
}

export function normalizeAssistantPlaces(places) {
  if (!Array.isArray(places)) return [];
  return places.map(normalizeAssistantPlace).filter(Boolean).slice(0, 3);
}

export function normalizeAssistantResponse(response) {
  if (
    !response ||
    typeof response !== "object" ||
    Array.isArray(response) ||
    typeof response.answer !== "string" ||
    !response.answer.trim()
  ) return null;

  return {
    answer: response.answer.trim(),
    places: normalizeAssistantPlaces(response.places),
  };
}

export function normalizeSavedAssistantMessages(saved, limit = MAX_SAVED_ASSISTANT_MESSAGES) {
  if (!Array.isArray(saved)) return [];
  return saved
    .filter(
      (message) =>
        message &&
        (message.role === "user" || message.role === "assistant") &&
        typeof message.content === "string"
    )
    .map((message) => ({
      role: message.role,
      content: message.content,
      ...(typeof message.id === "string" ? { id: message.id } : {}),
      places: message.role === "assistant" ? normalizeAssistantPlaces(message.places) : [],
    }))
    .slice(-limit);
}

export function restoreAssistantMessages(
  storage,
  storageKey,
  limit = MAX_SAVED_ASSISTANT_MESSAGES,
  onError,
) {
  try {
    const saved = JSON.parse(storage.getItem(storageKey) ?? "[]");
    return normalizeSavedAssistantMessages(saved, limit);
  } catch (error) {
    onError?.(error);
    return [];
  }
}

export function saveAssistantMessages(
  storage,
  storageKey,
  messages,
  limit = MAX_SAVED_ASSISTANT_MESSAGES,
) {
  if (!Array.isArray(messages) || messages.length === 0) {
    storage.removeItem(storageKey);
    return;
  }
  storage.setItem(storageKey, JSON.stringify(messages.slice(-limit)));
}

export function clearAssistantMessages(storage, storageKey) {
  storage.removeItem(storageKey);
}

export function findFirstMappablePlace(places, mappablePlaceIds) {
  if (!Array.isArray(places) || !mappablePlaceIds || typeof mappablePlaceIds.has !== "function") {
    return null;
  }
  return places.find(
    (place) => place && mappablePlaceIds.has(String(place.place_id))
  ) ?? null;
}

export function createAssistantFocusRequestForPlaces(places, mappablePlaceIds, requestId) {
  const place = findFirstMappablePlace(places, mappablePlaceIds);
  return place ? createAssistantFocusRequest(place.place_id, requestId) : null;
}

export function createAssistantFocusRequest(placeId, requestId) {
  if (placeId === null || placeId === undefined || !Number.isSafeInteger(requestId) || requestId < 1) {
    return null;
  }
  const normalizedPlaceId = String(placeId).trim();
  if (!normalizedPlaceId) return null;
  return { requestId, placeId: normalizedPlaceId };
}

export function isNewAssistantFocusRequest(request, lastHandledRequestId) {
  return Boolean(
    request &&
    Number.isSafeInteger(request.requestId) &&
    request.requestId > 0 &&
    request.placeId &&
    request.requestId !== lastHandledRequestId
  );
}

export function shouldAutoFocusAssistantResponse({ isChatOpen, responseReceivedNow, places }) {
  return Boolean(isChatOpen && responseReceivedNow && Array.isArray(places) && places.length > 0);
}
