import { createBackendUnavailableError, IS_STATIC_DEMO_MODE } from "./api.js";

const viteEnvironment = import.meta.env ?? {};
const API_BASE_URL = (viteEnvironment.VITE_API_BASE_URL ?? '/api').replace(/\/$/, '')

async function request(path, { method = 'GET', body } = {}) {
  if (IS_STATIC_DEMO_MODE) throw createBackendUnavailableError("Quản trị");
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method,
    credentials: 'include',
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    if (response.status === 401) window.dispatchEvent(new CustomEvent('hcd:auth-expired'))
    const detail = Array.isArray(data.detail)
      ? data.detail.map((item) => item.msg).join(' ')
      : data.detail
    throw new Error(typeof detail === 'string' ? detail : `Yêu cầu thất bại (${response.status}).`)
  }
  return data
}

export function getAdminDashboard() {
  return request('/admin/dashboard')
}

export function getAdminAccounts(query = '', offset = 0) {
  const params = new URLSearchParams()
  params.set('limit', '50')
  params.set('offset', String(offset))
  if (query.trim()) params.set('q', query.trim())
  return request(`/admin/accounts?${params}`)
}

export function updateAccountLock(userId, locked) {
  return request(`/admin/accounts/${userId}/status`, {
    method: 'PATCH',
    body: { locked },
  })
}

export function getAdminRecords(entity, query = '', offset = 0, limit = 100) {
  const params = new URLSearchParams()
  params.set('limit', String(limit))
  params.set('offset', String(offset))
  if (query.trim()) params.set('q', query.trim())
  return request(`/admin/data/${entity}?${params}`)
}

export function saveAdminRecord(entity, id, values) {
  const editing = Boolean(id)
  const path = `/admin/data/${entity}${editing ? `/${encodeURIComponent(id)}` : ''}`
  return request(path, { method: editing ? 'PUT' : 'POST', body: values })
}

export function deleteAdminRecord(entity, id) {
  return request(`/admin/data/${entity}/${encodeURIComponent(id)}`, { method: 'DELETE' })
}

export async function uploadAdminImage(file) {
  if (IS_STATIC_DEMO_MODE) throw createBackendUnavailableError("Tải ảnh quản trị");
  const formData = new FormData()
  formData.append('file', file)
  const response = await fetch(`${API_BASE_URL}/admin/uploads/images`, {
    method: 'POST',
    credentials: 'include',
    body: formData,
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    if (response.status === 401) window.dispatchEvent(new CustomEvent('hcd:auth-expired'))
    const detail = Array.isArray(data.detail)
      ? data.detail.map((item) => item.msg).join(' ')
      : data.detail
    throw new Error(typeof detail === 'string' ? detail : `Tải ảnh thất bại (${response.status}).`)
  }
  return data
}
