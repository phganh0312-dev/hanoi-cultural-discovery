import { useEffect, useRef, useState } from "react";
import {
  LoaderCircle,
  MessageCircle,
  MessageSquarePlus,
  Minimize2,
  Pencil,
  Save,
  Send,
  X,
} from "lucide-react";
import AssistantPlaceCard from "./AssistantPlaceCard.jsx";
import MintBlob from "./MintBlob.jsx";
import { sendAssistantMessage, updateCompanionName } from "../services/api.js";
import {
  clearAssistantMessages,
  MAX_SAVED_ASSISTANT_MESSAGES,
  normalizeAssistantPlaces,
  restoreAssistantMessages,
  saveAssistantMessages,
  shouldAutoFocusAssistantResponse,
} from "../utils/assistantLogic.js";
import { getDiaryAIConsent } from "../utils/diaryAIConsent.js";
import "./DinosaurCompanion.css";

const HISTORY_STORAGE_PREFIX = "hcd-dinosaur-chat-v1";
const MAX_CONTEXT_MESSAGES = 12;
const REQUEST_TIMEOUT_MS = 65_000;
const STARTER_QUESTIONS = [
  "Tìm nơi yên tĩnh, miễn phí.",
  "Có gì thú vị ở khu vực Hoàn Kiếm?",
  "Tìm địa điểm mang nét văn hóa truyền thống.",
  "Có nơi nào phù hợp để giao lưu văn hóa không?",
];

function readSavedMessages(storageKey) {
  try {
    return restoreAssistantMessages(
      window.sessionStorage,
      storageKey,
      MAX_SAVED_ASSISTANT_MESSAGES,
      (error) => console.warn("Unable to restore the AI chat history for this session.", error),
    );
  } catch (error) {
    console.warn("Unable to restore the AI chat history for this session.", error);
    return [];
  }
}

function useReducedMotion() {
  const [reducedMotion, setReducedMotion] = useState(false);

  useEffect(() => {
    const mediaQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
    const updatePreference = () => setReducedMotion(mediaQuery.matches);
    updatePreference();
    mediaQuery.addEventListener("change", updatePreference);
    return () => mediaQuery.removeEventListener("change", updatePreference);
  }, []);

  return reducedMotion;
}

function getRequestErrorMessage(error, didTimeout) {
  if (didTimeout) return "Yêu cầu mất quá nhiều thời gian. Câu hỏi vẫn được giữ để bạn thử lại.";
  if (error?.kind === "network") return "Không thể kết nối tới máy chủ. Hãy kiểm tra mạng rồi thử lại.";
  if (error?.kind === "response") return "Máy chủ trả về câu trả lời không hợp lệ. Bạn có thể thử lại.";
  if (error?.kind === "http") return error.message || "Máy chủ chưa xử lý được yêu cầu. Bạn có thể thử lại.";
  if (error?.name === "AbortError") return "Yêu cầu đã bị hủy. Bạn có thể thử lại.";
  return error?.message || "Không thể gửi tin nhắn lúc này. Bạn có thể thử lại.";
}

export default function DinosaurCompanion({
  currentUser,
  selectedPlaceId,
  selectedPlaceName,
  mappablePlaceIds,
  onPlacesReceived,
  onViewPlace,
  onRequestLogin,
  onCompanionNameChange,
  notice,
  hasDiaryEntries = false,
}) {
  const historyStorageKey = `${HISTORY_STORAGE_PREFIX}:${currentUser?.user_id ?? "guest"}`;
  const companionName = currentUser?.dino_name?.trim() || "Dino";
  const [messages, setMessages] = useState(() => readSavedMessages(historyStorageKey));
  const [message, setMessage] = useState("");
  const [isOpen, setIsOpen] = useState(false);
  const [isMinimized, setIsMinimized] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState("");
  const [retryQuestion, setRetryQuestion] = useState(null);
  const [keyboardInset, setKeyboardInset] = useState(0);
  const [isEditingName, setIsEditingName] = useState(false);
  const [draftName, setDraftName] = useState("");
  const [isSavingName, setIsSavingName] = useState(false);
  const [nameError, setNameError] = useState("");
  const [journalAccess] = useState(() => getDiaryAIConsent(currentUser?.user_id));
  const reducedMotion = useReducedMotion();
  const conversationRef = useRef(null);
  const inputRef = useRef(null);
  const requestLockRef = useRef(false);
  const activeRequestRef = useRef(null);
  const mountedRef = useRef(false);
  const chatOpenRef = useRef(false);
  const onPlacesReceivedRef = useRef(onPlacesReceived);
  const seenNoticeRef = useRef(0);

  useEffect(() => {
    onPlacesReceivedRef.current = onPlacesReceived;
  }, [onPlacesReceived]);

  useEffect(() => {
    try {
      saveAssistantMessages(
        window.sessionStorage,
        historyStorageKey,
        messages,
        MAX_SAVED_ASSISTANT_MESSAGES,
      );
    } catch (storageError) {
      console.warn("Unable to save the AI chat history for this session.", storageError);
    }
  }, [historyStorageKey, messages]);

  useEffect(() => {
    conversationRef.current?.scrollTo({
      top: conversationRef.current.scrollHeight,
      behavior: reducedMotion ? "auto" : "smooth",
    });
  }, [isOpen, messages, isSending, reducedMotion]);

  useEffect(() => {
    if (isOpen && !window.matchMedia("(pointer: coarse)").matches) {
      inputRef.current?.focus();
    }
  }, [isOpen]);

  useEffect(() => {
    if (!isOpen || !window.visualViewport) return undefined;

    const viewport = window.visualViewport;
    const updateKeyboardInset = () => {
      const visibleBottom = viewport.height + viewport.offsetTop;
      setKeyboardInset(Math.max(0, Math.round(window.innerHeight - visibleBottom)));
    };

    viewport.addEventListener("resize", updateKeyboardInset);
    viewport.addEventListener("scroll", updateKeyboardInset);
    updateKeyboardInset();
    return () => {
      viewport.removeEventListener("resize", updateKeyboardInset);
      viewport.removeEventListener("scroll", updateKeyboardInset);
    };
  }, [isOpen]);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      const activeRequest = activeRequestRef.current;
      if (activeRequest) {
        window.clearTimeout(activeRequest.timeoutId);
        activeRequest.controller.abort();
      }
    };
  }, []);

  useEffect(() => {
    if (!notice?.id || notice.id === seenNoticeRef.current) return;
    seenNoticeRef.current = notice.id;
    setMessages((current) => [
      ...current,
      { role: "assistant", content: notice.text, id: `local-${notice.id}` },
    ]);
  }, [notice?.id, notice?.text]);

  function openConversation() {
    chatOpenRef.current = true;
    setIsOpen(true);
    setIsMinimized(false);
  }

  function closeConversation() {
    chatOpenRef.current = false;
    setIsOpen(false);
    setIsMinimized(false);
  }

  function startNewConversation() {
    if (requestLockRef.current) return;
    try {
      clearAssistantMessages(window.sessionStorage, historyStorageKey);
    } catch (storageError) {
      console.warn("Unable to clear the AI chat history for this session.", storageError);
    }
    setMessages([]);
    setMessage("");
    setError("");
    setRetryQuestion(null);
  }

  function beginNameEdit() {
    setNameError("");
    if (!currentUser) {
      onRequestLogin?.();
      return;
    }
    setDraftName(companionName);
    setIsEditingName(true);
  }

  async function saveCompanionName(event) {
    event.preventDefault();
    const nextName = draftName.trim();
    if (!nextName || nextName.length > 32) {
      setNameError("Tên cần có từ 1 đến 32 ký tự.");
      return;
    }

    setIsSavingName(true);
    setNameError("");
    try {
      const updatedUser = await updateCompanionName(nextName);
      onCompanionNameChange?.(updatedUser);
      setIsEditingName(false);
    } catch (requestError) {
      if (requestError.status === 401) {
        setNameError("Phiên đăng nhập đã hết hạn. Đăng nhập lại rồi bấm lưu tên nhé.");
        onRequestLogin?.();
      } else {
        setNameError(requestError.message || "Chưa lưu được tên. Bạn thử lại nhé.");
      }
    } finally {
      setIsSavingName(false);
    }
  }

  async function sendQuestion(question, placeId = selectedPlaceId) {
    const content = typeof question === "string" ? question.trim() : "";
    if (!content || requestLockRef.current) return;

    requestLockRef.current = true;
    const userMessageId = `${Date.now()}-user`;
    const controller = new AbortController();
    let didTimeout = false;
    const timeoutId = window.setTimeout(() => {
      didTimeout = true;
      controller.abort();
    }, REQUEST_TIMEOUT_MS);
    activeRequestRef.current = { controller, timeoutId };

    setError("");
    setRetryQuestion(null);
    setIsSending(true);
    setMessages((current) => [...current, { role: "user", content, id: userMessageId }]);

    try {
      const history = messages.slice(-MAX_CONTEXT_MESSAGES).map(({ role, content: text }) => ({
        role,
        content: text,
      }));
      const response = await sendAssistantMessage({
        message: content,
        history,
        selected_place_id: placeId == null ? null : String(placeId),
        allow_personal_context: Boolean(hasDiaryEntries && journalAccess === "allowed"),
      }, { signal: controller.signal });

      if (!response || typeof response.answer !== "string" || !response.answer.trim()) {
        const responseError = new Error("Máy chủ trả về câu trả lời không hợp lệ.");
        responseError.kind = "response";
        throw responseError;
      }

      if (mountedRef.current) {
        const places = normalizeAssistantPlaces(response.places);
        setMessages((current) => [
          ...current,
          {
            role: "assistant",
            content: response.answer.trim(),
            places,
            id: `${Date.now()}-assistant`,
          },
        ]);
        if (shouldAutoFocusAssistantResponse({
          isChatOpen: chatOpenRef.current,
          responseReceivedNow: true,
          places,
        })) {
          onPlacesReceivedRef.current?.(places);
        }
        setMessage("");
        setRetryQuestion(null);
      }
    } catch (requestError) {
      if (mountedRef.current) {
        setMessages((current) => current.filter((item) => item.id !== userMessageId));
        setMessage(content);
        setRetryQuestion({ content, placeId });
        setError(getRequestErrorMessage(requestError, didTimeout));
      }
    } finally {
      window.clearTimeout(timeoutId);
      if (activeRequestRef.current?.controller === controller) activeRequestRef.current = null;
      requestLockRef.current = false;
      if (mountedRef.current) setIsSending(false);
    }
  }

  function handleSubmit(event) {
    event.preventDefault();
    void sendQuestion(message);
  }

  function handleMessageChange(event) {
    const nextMessage = event.target.value;
    setMessage(nextMessage);
    if (retryQuestion && nextMessage !== retryQuestion.content) {
      setRetryQuestion(null);
      setError("");
    }
  }

  function handleRetry() {
    if (!retryQuestion) return;
    void sendQuestion(retryQuestion.content, retryQuestion.placeId);
  }

  return (
    <div
      className={`dino-companion${selectedPlaceId ? " dino-companion--place-selected" : ""}${isOpen ? " dino-companion--open" : ""}`}
      aria-label="Bạn đồng hành Mint Blob"
    >
      {isOpen && (
        <section
          className="dino-chat-panel"
          aria-label="Trò chuyện với Mint Blob"
          style={{ "--dino-keyboard-inset": `${keyboardInset}px` }}
        >
          <header className="dino-chat-header">
            <MintBlob
              className="dino-chat-header-avatar"
              label={`${companionName}, bạn đồng hành`}
              animated
            />
            <span className="dino-chat-heading">
              <strong>{companionName} · bạn đồng hành</strong>
              <small>Khám phá Hà Nội cùng mình</small>
            </span>
            <button
              type="button"
              className="dino-chat-control dino-name-control"
              aria-label={currentUser ? "Đổi tên bạn đồng hành" : "Đăng nhập để đặt tên bạn đồng hành"}
              title={currentUser ? "Đổi tên bạn đồng hành" : "Đăng nhập để đặt tên"}
              onClick={beginNameEdit}
            >
              <Pencil size={15} />
            </button>
            <button
              type="button"
              className="dino-chat-control dino-new-chat"
              aria-label="Hội thoại mới"
              title="Hội thoại mới"
              disabled={isSending}
              onClick={startNewConversation}
            >
              <MessageSquarePlus size={16} />
              <span className="dino-new-chat-label">Mới</span>
            </button>
            <button
              type="button"
              className="dino-chat-control"
              aria-label="Thu nhỏ cuộc trò chuyện"
              onClick={() => {
                chatOpenRef.current = false;
                setIsOpen(false);
                setIsMinimized(true);
              }}
            >
              <Minimize2 size={16} />
            </button>
            <button
              type="button"
              className="dino-chat-control"
              aria-label="Đóng cuộc trò chuyện"
              onClick={closeConversation}
            >
              <X size={17} />
            </button>
          </header>

          {isEditingName && (
            <form className="dino-name-form" onSubmit={saveCompanionName}>
              <label htmlFor="dino-companion-name">Tên bạn đặt cho mình</label>
              <div className="dino-name-input-row">
                <input
                  id="dino-companion-name"
                  value={draftName}
                  maxLength={32}
                  autoFocus
                  onChange={(event) => setDraftName(event.target.value)}
                  disabled={isSavingName}
                />
                <button className="dino-chat-control" type="submit" aria-label="Lưu tên" disabled={isSavingName}>
                  {isSavingName ? <LoaderCircle size={16} className="dino-chat-spinner" /> : <Save size={16} />}
                </button>
                <button
                  className="dino-chat-control"
                  type="button"
                  aria-label="Hủy đổi tên"
                  disabled={isSavingName}
                  onClick={() => { setNameError(""); setIsEditingName(false); }}
                >
                  <X size={16} />
                </button>
              </div>
              {nameError && <p className="dino-name-error" role="alert">{nameError}</p>}
            </form>
          )}

          {selectedPlaceName && <p className="dino-chat-context">Đang xem: {selectedPlaceName}</p>}

          <div className="dino-chat-messages" ref={conversationRef} aria-live="polite">
            {messages.length === 0 && !retryQuestion && (
              <div className="dino-chat-empty-state">
                <div className="dino-chat-welcome">
                  <MintBlob
                    className="dino-chat-welcome-avatar"
                    label={`${companionName} đang chào bạn`}
                    animated
                  />
                  <p>
                    Xin chào{currentUser?.display_name ? ` ${currentUser.display_name}` : ""}, mình là {companionName}.
                    Mình có thể cùng bạn khám phá Hà Nội.
                  </p>
                  {currentUser && companionName === "Dino" && (
                    <button type="button" className="dino-set-name-link" onClick={beginNameEdit}>
                      Đặt tên riêng cho mình
                    </button>
                  )}
                </div>
                <div className="dino-chat-suggestions" role="group" aria-label="Câu hỏi gợi ý">
                  {STARTER_QUESTIONS.map((suggestion) => (
                    <button
                      type="button"
                      className="dino-chat-suggestion"
                      key={suggestion}
                      disabled={isSending}
                      onClick={() => {
                        setMessage(suggestion);
                        void sendQuestion(suggestion);
                      }}
                    >
                      {suggestion}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((item, index) => {
              const messageKey = item.id ?? `${item.role}-${index}`;
              if (item.role !== "assistant") {
                return <p className="dino-chat-message dino-chat-message--user" key={messageKey}>{item.content}</p>;
              }

              const places = normalizeAssistantPlaces(item.places);
              return (
                <div className="dino-chat-assistant-response" key={messageKey}>
                  <MintBlob className="dino-chat-message-avatar" label={`${companionName} trả lời`} />
                  <div className="dino-chat-assistant-content">
                    <p className="dino-chat-message dino-chat-message--assistant">{item.content}</p>
                    {places.length > 0 && (
                      <div className="dino-chat-place-cards">
                        {places.map((place) => (
                          <AssistantPlaceCard
                            key={place.place_id}
                            place={place}
                            canViewOnMap={Boolean(mappablePlaceIds?.has(String(place.place_id)))}
                            onViewOnMap={onViewPlace}
                          />
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              );
            })}

            {isSending && (
              <div className="dino-chat-thinking" role="status">
                <LoaderCircle size={16} className="dino-chat-spinner" />
                <span>Đang tìm và chuẩn bị gợi ý...</span>
              </div>
            )}
            <div className="dino-chat-scroll-anchor" />
          </div>

          {error && (
            <div className="dino-chat-error-row" role="alert">
              <p className="dino-chat-error">{error}</p>
              {retryQuestion && (
                <button type="button" className="dino-chat-retry" disabled={isSending} onClick={handleRetry}>
                  Thử lại
                </button>
              )}
            </div>
          )}

          <form className="dino-chat-form" onSubmit={handleSubmit}>
            <textarea
              ref={inputRef}
              value={message}
              onChange={handleMessageChange}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  event.currentTarget.form?.requestSubmit();
                }
              }}
              maxLength={2000}
              placeholder="Tìm địa điểm hoặc hỏi mình nhé…"
              aria-label="Tin nhắn cho bạn đồng hành"
              rows={2}
              disabled={isSending}
            />
            <button type="submit" className="dino-chat-send" disabled={!message.trim() || isSending} aria-label="Gửi tin nhắn">
              <Send size={17} />
            </button>
          </form>
          <p className="dino-chat-note">
            {!currentUser
              ? "AI không truy cập nhật ký cá nhân khi bạn chưa đăng nhập."
              : journalAccess === "allowed" && hasDiaryEntries
                ? "AI có thể tham khảo nhật ký theo quyền bạn bật trong Cài đặt tài khoản; ảnh không được gửi."
                : journalAccess === "allowed"
                  ? "Quyền tham khảo nhật ký đang bật trong Cài đặt tài khoản; ảnh không được gửi."
                  : "Bạn có thể quản lý quyền tham khảo nhật ký trong Cài đặt tài khoản."}
          </p>
        </section>
      )}

      {isMinimized && !isOpen && (
        <div className="dino-minimized">
          <button type="button" onClick={openConversation}>
            <MessageCircle size={16} />
            <span>Tiếp tục trò chuyện</span>
          </button>
          <button type="button" onClick={closeConversation} aria-label="Đóng cuộc trò chuyện">
            <X size={15} />
          </button>
        </div>
      )}

      <button
        type="button"
        className="dino-avatar-button"
        onClick={openConversation}
        aria-label={isOpen ? "Mở lại cuộc trò chuyện" : "Trò chuyện với Mint Blob"}
        aria-expanded={isOpen}
      >
        <MintBlob className="dino-avatar-mascot" label={`${companionName}, cục bông xanh đồng hành`} animated />
      </button>
    </div>
  );
}
