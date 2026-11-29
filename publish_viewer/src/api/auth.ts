import { apiClient } from './client'
import type { components } from '../types/api.d.ts'

export type Account = components['schemas']['AccountResponse']
export type SessionInfo = components['schemas']['LoginResponse']

export function login(username: string, password: string): Promise<SessionInfo> {
  return apiClient.post<SessionInfo>('/auth/login', { username, password })
}

/** ページ再読み込み後、既存のセッションCookieからcsrf_tokenを再取得する（単位3、
 * `publish_server/app/api/auth.py`の`GET /auth/session`）。未ログインなら401が投げられる。 */
export function fetchSession(): Promise<SessionInfo> {
  return apiClient.get<SessionInfo>('/auth/session')
}

export function logout(csrfToken: string): Promise<void> {
  return apiClient.post<void>('/auth/logout', undefined, csrfToken)
}
