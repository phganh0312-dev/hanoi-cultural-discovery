const STORAGE_PREFIX = "hcd-diary-ai-consent-v1";

function storageKey(userId) {
  return `${STORAGE_PREFIX}:${userId}`;
}

export function getDiaryAIConsent(userId) {
  if (userId == null) return null;
  try {
    const value = window.sessionStorage.getItem(storageKey(userId));
    return value === "allowed" || value === "denied" ? value : null;
  } catch {
    return null;
  }
}

export function setDiaryAIConsent(userId, value) {
  if (userId == null) return;
  try {
    if (value === "allowed" || value === "denied") {
      window.sessionStorage.setItem(storageKey(userId), value);
    } else {
      window.sessionStorage.removeItem(storageKey(userId));
    }
  } catch {
    // The setting remains available for the current mounted view when storage is blocked.
  }
}
