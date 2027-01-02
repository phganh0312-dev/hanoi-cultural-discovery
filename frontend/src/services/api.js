import { normalizeAssistantResponse } from "../utils/assistantLogic.js";
import {
  DEMO_CATEGORIES,
  DEMO_EVENTS,
  DEMO_TAGS,
  getDemoEventSchedules,
  getDemoPlaceTags,
  getDemoPlaces,
} from "../data/demoCatalog.js";

const viteEnvironment = import.meta.env ?? {};
const API_BASE_URL = (viteEnvironment.VITE_API_BASE_URL ?? '/api').replace(/\/$/, '')
export const IS_STATIC_DEMO_MODE = viteEnvironment.VITE_DEMO_MODE === "true";
export const STATIC_DEMO_NOTICE = "Bản demo đang dùng danh mục mẫu tĩnh; đăng nhập, AI, yêu thích, đánh giá, nhật ký và quản trị cần backend.";

export function createBackendUnavailableError(feature = "Tính năng này") {
  const error = new Error(`${feature} chưa khả dụng vì bản demo GitHub Pages chưa kết nối backend.`);
  error.kind = "backend-unavailable";
  return error;
}

async function request(path, { signal, method = 'GET', body } = {}) {
  if (IS_STATIC_DEMO_MODE) throw createBackendUnavailableError();
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method,
    signal,
    credentials: 'include',
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    if (
      response.status === 401 &&
      ((path.startsWith('/auth/') && (path !== '/auth/me' || method !== 'GET')) || path === '/assistant/chat')
    ) {
      window.dispatchEvent(new CustomEvent('hcd:auth-expired'))
    }
    const detail = Array.isArray(data.detail)
      ? data.detail[0]?.msg
      : data.detail
    const error = new Error(typeof detail === 'string' ? detail : `Yêu cầu thất bại (${response.status}).`)
    error.kind = 'http'
    error.status = response.status
    throw error
  }
  return data
}

async function requestForm(path, { method = 'POST', body, signal } = {}) {
  if (IS_STATIC_DEMO_MODE) throw createBackendUnavailableError();
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method,
    signal,
    credentials: 'include',
    body,
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    if (response.status === 401 && path.startsWith('/auth/')) {
      window.dispatchEvent(new CustomEvent('hcd:auth-expired'))
    }
    const detail = Array.isArray(data.detail) ? data.detail[0]?.msg : data.detail
    throw new Error(typeof detail === 'string' ? detail : `Yêu cầu thất bại (${response.status}).`)
  }
  return data
}

export async function getPlaces(filters = {}, options = {}) {
  if (IS_STATIC_DEMO_MODE) return getDemoPlaces(filters);
  const query = new URLSearchParams()
  if (filters.keyword) query.set('keyword', filters.keyword)
  if (filters.categoryId) query.set('category_id', filters.categoryId)
  if (filters.ward) query.set('ward', filters.ward)
  if (filters.tagId) query.set('tag_id', filters.tagId)
  if (options.limit != null) query.set('limit', String(options.limit))
  if (options.offset != null) query.set('offset', String(options.offset))

  const queryString = query.toString()
  const result = await request(`/places/${queryString ? `?${queryString}` : ''}`, options)
  return result.data
}

export async function getCategories(options = {}) {
  if (IS_STATIC_DEMO_MODE) return DEMO_CATEGORIES;
  const result = await request('/categories/', options)
  return result.data
}

export async function getTags(options = {}) {
  if (IS_STATIC_DEMO_MODE) return DEMO_TAGS;
  const result = await request('/tags/', options)
  return result.data
}

export async function getPlaceTags(placeId, options = {}) {
  if (IS_STATIC_DEMO_MODE) return getDemoPlaceTags(placeId);
  const result = await request(`/places/${encodeURIComponent(placeId)}/tags`, options)
  return result.data
}

export async function getEvents(options = {}) {
  if (IS_STATIC_DEMO_MODE) return DEMO_EVENTS;
  const query = new URLSearchParams()
  if (options.limit != null) query.set('limit', String(options.limit))
  if (options.offset != null) query.set('offset', String(options.offset))
  const result = await request(`/events/${query.size ? `?${query}` : ''}`, options)
  return result.data
}

export async function getEventSchedules(eventId, options = {}) {
  if (IS_STATIC_DEMO_MODE) return getDemoEventSchedules(eventId);
  const result = await request(`/events/${encodeURIComponent(eventId)}/schedules`, options)
  return result.data
}

export function getCurrentUser(options) {
  return request('/auth/me', options)
}

export function updateProfile(displayName) {
  return request('/auth/me', { method: 'PATCH', body: { display_name: displayName } })
}

export function updateCompanionName(dinoName) {
  return request('/auth/me/companion-name', {
    method: 'PATCH',
    body: { dino_name: dinoName },
  })
}

export function changePassword(passwords) {
  return request('/auth/change-password', { method: 'POST', body: passwords })
}

export function getFavorites(options) {
  return request('/auth/favorites', options)
}

export function addFavorite(placeId) {
  return request(`/auth/favorites/${encodeURIComponent(placeId)}`, { method: 'POST' })
}

export function removeFavorite(placeId) {
  return request(`/auth/favorites/${encodeURIComponent(placeId)}`, { method: 'DELETE' })
}

export function getPlaceReviews(placeId, options = {}) {
  const query = new URLSearchParams()
  if (options.limit != null) query.set('limit', String(options.limit))
  if (options.offset != null) query.set('offset', String(options.offset))
  const path = `/places/${encodeURIComponent(placeId)}/reviews${query.size ? `?${query}` : ''}`
  return request(path, options)
}

export function getMyPlaceReview(placeId, options = {}) {
  return request(`/auth/reviews/${encodeURIComponent(placeId)}`, options)
}

export function createPlaceReview(placeId, review) {
  return request(`/places/${encodeURIComponent(placeId)}/reviews`, {
    method: 'POST',
    body: review,
  })
}

export function updateMyPlaceReview(placeId, review) {
  return request(`/auth/reviews/${encodeURIComponent(placeId)}`, {
    method: 'PUT',
    body: review,
  })
}

export function deleteMyPlaceReview(placeId) {
  return request(`/auth/reviews/${encodeURIComponent(placeId)}`, { method: 'DELETE' })
}

export async function sendAssistantMessage(payload, options = {}) {
  try {
    const response = await request('/assistant/chat', {
      ...options,
      method: 'POST',
      body: payload,
    })
    const normalizedResponse = normalizeAssistantResponse(response)
    if (!normalizedResponse) {
      const error = new Error('Máy chủ trả về câu trả lời không hợp lệ.')
      error.kind = 'response'
      throw error
    }
    return normalizedResponse
  } catch (error) {
    if (error?.kind || error?.name === 'AbortError') throw error
    const networkError = new Error('Không thể kết nối tới máy chủ. Hãy kiểm tra mạng rồi thử lại.')
    networkError.kind = 'network'
    throw networkError
  }
}

export function getExplorationHistory(options) {
  return request('/auth/history', options)
}

export function recordPlaceVisit(placeId, options = {}) {
  return request(`/auth/history/${encodeURIComponent(placeId)}`, { ...options, method: 'POST' })
}

export function logout() {
  return request('/auth/logout', { method: 'POST' })
}

export async function uploadProfileAvatar(file) {
  if (IS_STATIC_DEMO_MODE) throw createBackendUnavailableError("Tải ảnh đại diện");
  const formData = new FormData()
  formData.append('file', file)
  const response = await fetch(`${API_BASE_URL}/auth/me/avatar`, {
    method: 'POST',
    credentials: 'include',
    body: formData,
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    if (response.status === 401) window.dispatchEvent(new CustomEvent('hcd:auth-expired'))
    const detail = Array.isArray(data.detail) ? data.detail[0]?.msg : data.detail
    throw new Error(typeof detail === 'string' ? detail : `Tải ảnh thất bại (${response.status}).`)
  }
  return data
}

export function removeProfileAvatar() {
  return request('/auth/me/avatar', { method: 'DELETE' })
}

export function getPersonalPlaces(options = {}) {
  const query = new URLSearchParams()
  if (options.limit != null) query.set('limit', String(options.limit))
  if (options.offset != null) query.set('offset', String(options.offset))
  return request(`/auth/memories/places${query.size ? `?${query}` : ''}`, options)
}

export function createPersonalPlace(formData) {
  return requestForm('/auth/memories/places', { body: formData })
}

export function updatePersonalPlace(placeId, formData) {
  return requestForm(`/auth/memories/places/${encodeURIComponent(placeId)}`, {
    method: 'PUT',
    body: formData,
  })
}

export function deletePersonalPlace(placeId) {
  return request(`/auth/memories/places/${encodeURIComponent(placeId)}`, { method: 'DELETE' })
}

export function getDiaryEntries(options = {}) {
  const query = new URLSearchParams()
  if (options.limit != null) query.set('limit', String(options.limit))
  if (options.offset != null) query.set('offset', String(options.offset))
  return request(`/auth/memories/diary${query.size ? `?${query}` : ''}`, options)
}

export function createDiaryEntry(formData) {
  return requestForm('/auth/memories/diary', { body: formData })
}

export function updateDiaryEntry(entryId, formData) {
  return requestForm(`/auth/memories/diary/${encodeURIComponent(entryId)}`, {
    method: 'PUT',
    body: formData,
  })
}

export function deleteDiaryEntry(entryId) {
  return request(`/auth/memories/diary/${encodeURIComponent(entryId)}`, { method: 'DELETE' })
}
