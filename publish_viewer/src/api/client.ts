import { t } from '../locales/t'
import { CSRF_HEADER_NAME } from '../constants/api'

/**
 * APIクライアント共通処理（frontend/src/api/client.tsと同じApiError設計）。publish_server
 * （`app/api/errors.py`）のエラー応答形式は常に`{"error": {"code", "message"}}`で、
 * `details`/`reason`やリクエストID相関ヘッダは持たない（backendとは別実装、D-24）ため
 * frontend版よりも単純化している。
 *
 * セッションはCookie（HttpOnly）のため、すべてのリクエストに`credentials: 'include'`を
 * 付与する。状態変更リクエスト（POST/DELETE）はCSRFトークンを呼び出し側から明示的に渡す
 * （`AuthContext`がメモリ上に保持する値。モジュール内のグローバル変数にはしない）。
 */

// 既定は相対パス（開発時のVite proxy、またはpublish_serverを同一オリジンへリバースプロキシ
// する配信構成向け）。publish_serverを別サブドメインとして配信する構成（単位6で判明、
// docs/INFRASTRUCTURE.md 9〜10章）では、ビルド時に`VITE_API_BASE_URL`を設定して絶対URLへ
// 切り替える（Viteの環境変数はビルド時に埋め込まれる、公式仕組み）。
const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api/v1'

export class ApiError extends Error {
  readonly code: string

  constructor(code: string, message: string) {
    super(message)
    this.code = code
  }

  /** エラーコードに対応するロケール文言（未登録コードは既定文言）。 */
  get localizedMessage(): string {
    const key = `errors.${this.code}`
    const localized = t(key)
    return localized === key ? t('errors.default') : localized
  }
}

/** 例外からユーザー表示用の文言を求める（ApiError以外は既定文言）。 */
export function apiErrorMessage(error: unknown): string {
  return error instanceof ApiError ? error.localizedMessage : t('errors.default')
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      ...init,
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', ...init.headers },
    })
  } catch {
    throw new ApiError('NETWORK_ERROR', t('errors.NETWORK_ERROR'))
  }

  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as {
      error?: { code?: string; message?: string }
    } | null
    throw new ApiError(body?.error?.code ?? 'INTERNAL_ERROR', body?.error?.message ?? t('errors.default'))
  }

  if (response.status === 204) {
    return undefined as T
  }
  return (await response.json()) as T
}

function withCsrf(csrfToken: string | undefined): Record<string, string> | undefined {
  return csrfToken ? { [CSRF_HEADER_NAME]: csrfToken } : undefined
}

export const apiClient = {
  get: <T>(path: string): Promise<T> => request<T>(path),
  post: <T>(path: string, body?: unknown, csrfToken?: string): Promise<T> =>
    request<T>(path, {
      method: 'POST',
      body: body === undefined ? undefined : JSON.stringify(body),
      headers: withCsrf(csrfToken),
    }),
}
