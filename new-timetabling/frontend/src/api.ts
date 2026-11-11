import type { LoginResult, Resource } from './types'

const baseUrl = (import.meta.env.VITE_API_URL || '/api').replace(/\/$/, '')
let accessToken = sessionStorage.getItem('accessToken') || ''

export class ApiError extends Error { constructor(message: string, public readonly status: number) { super(message) } }
export function setAccessToken(token: string) { accessToken = token; token ? sessionStorage.setItem('accessToken', token) : sessionStorage.removeItem('accessToken') }
export function getAccessToken() { return accessToken }

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  headers.set('Accept', 'application/json')
  if (init.body) headers.set('Content-Type', 'application/json')
  if (accessToken) headers.set('Authorization', `Bearer ${accessToken}`)
  let response: Response
  try { response = await fetch(`${baseUrl}${path}`, { ...init, headers }) }
  catch { throw new ApiError('Não foi possível conectar à API. Verifique se o backend está ativo.', 0) }
  if (!response.ok) {
    const body = await response.json().catch(() => null) as { detail?: string; title?: string; errors?: Record<string, string[]> } | null
    const validation = body?.errors ? Object.values(body.errors).flat().join(' ') : ''
    throw new ApiError(validation || body?.detail || body?.title || `Erro ${response.status}.`, response.status)
  }
  return response.status === 204 ? undefined as T : response.json() as Promise<T>
}

export const api = {
  login: (email: string, password: string) => request<LoginResult>('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  get: <T>(path: string) => request<T>(path),
  create: <T>(resource: Resource, value: unknown) => request<T>(`/${resource}`, { method: 'POST', body: JSON.stringify(value) }),
  update: <T>(resource: Resource, id: string, value: unknown) => request<T>(`/${resource}/${id}`, { method: 'PUT', body: JSON.stringify(value) }),
  remove: (resource: Resource, id: string) => request<void>(`/${resource}/${id}`, { method: 'DELETE' }),
}
