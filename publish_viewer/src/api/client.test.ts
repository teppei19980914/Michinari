import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError, apiClient, apiErrorMessage } from './client'

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('apiClient', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn())
  })
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('GETが成功レスポンスのJSONを返す', async () => {
    vi.mocked(fetch).mockResolvedValue(jsonResponse({ hello: 'world' }))
    const result = await apiClient.get<{ hello: string }>('/view/goals')
    expect(result).toEqual({ hello: 'world' })
    expect(fetch).toHaveBeenCalledWith(
      '/api/v1/view/goals',
      expect.objectContaining({ credentials: 'include' }),
    )
  })

  it('204応答はundefinedを返す', async () => {
    vi.mocked(fetch).mockResolvedValue(new Response(null, { status: 204 }))
    const result = await apiClient.post<undefined>('/auth/logout', undefined, 'csrf')
    expect(result).toBeUndefined()
  })

  it('POSTはボディをJSON文字列化し、CSRFヘッダを付与する', async () => {
    vi.mocked(fetch).mockResolvedValue(jsonResponse({ ok: true }))
    await apiClient.post('/view/quiz/1/answer', { chosen_index: 0 }, 'csrf-value')
    const [, init] = vi.mocked(fetch).mock.calls[0]
    expect(init?.body).toBe(JSON.stringify({ chosen_index: 0 }))
    const headers = init?.headers as Record<string, string> | undefined
    expect(headers?.['X-CSRF-Token']).toBe('csrf-value')
  })

  it('csrfTokenを渡さないPOSTはCSRFヘッダを付与しない', async () => {
    vi.mocked(fetch).mockResolvedValue(jsonResponse({ ok: true }))
    await apiClient.post('/auth/login', { username: 'a', password: 'b' })
    const [, init] = vi.mocked(fetch).mock.calls[0]
    const headers = init?.headers as Record<string, string> | undefined
    expect(headers?.['X-CSRF-Token']).toBeUndefined()
  })

  it('エラー応答は本文のcode/messageを持つApiErrorを投げる', async () => {
    vi.mocked(fetch).mockResolvedValue(
      jsonResponse({ error: { code: 'NOT_FOUND', message: 'not found' } }, 404),
    )
    await expect(apiClient.get('/view/gantt/999')).rejects.toMatchObject({
      code: 'NOT_FOUND',
      message: 'not found',
    })
  })

  it('エラー応答の本文がJSONとして解析できない場合は既定のcode/messageになる', async () => {
    vi.mocked(fetch).mockResolvedValue(new Response('not json', { status: 500 }))
    await expect(apiClient.get('/view/goals')).rejects.toMatchObject({ code: 'INTERNAL_ERROR' })
  })

  it('fetch自体が失敗した場合はNETWORK_ERRORのApiErrorを投げる', async () => {
    vi.mocked(fetch).mockRejectedValue(new TypeError('network down'))
    await expect(apiClient.get('/view/goals')).rejects.toMatchObject({ code: 'NETWORK_ERROR' })
  })
})

describe('ApiError.localizedMessage / apiErrorMessage', () => {
  it('登録済みコードはロケール文言を返す', () => {
    const error = new ApiError('SESSION_REQUIRED', 'session required')
    expect(error.localizedMessage).toBe('セッションが切れました。再度ログインしてください。')
  })

  it('未登録コードは既定文言を返す', () => {
    const error = new ApiError('SOME_UNKNOWN_CODE', 'x')
    expect(error.localizedMessage).toBe('エラーが発生しました。')
  })

  it('apiErrorMessageはApiError以外には既定文言を返す', () => {
    expect(apiErrorMessage(new Error('plain error'))).toBe('エラーが発生しました。')
  })

  it('apiErrorMessageはApiErrorならlocalizedMessageを返す', () => {
    expect(apiErrorMessage(new ApiError('NOT_FOUND', 'x'))).toBe(
      'この項目は見つかりません（公開が停止された可能性があります）。',
    )
  })
})
