import { describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { QueryClientProvider, QueryClient } from '@tanstack/react-query'
import { ErrorState } from './ErrorState'
import { ApiError } from '../api/client'
import { AuthContext } from '../features/auth/useAuth'
import { accountFixture } from '../test/fixtures'

function renderErrorState(error: unknown, onRetry?: () => void, clearSession = vi.fn()) {
  const queryClient = new QueryClient()
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={['/gantt/1']}>
        <AuthContext.Provider
          value={{
            status: 'authenticated',
            account: accountFixture(),
            csrfToken: 'csrf',
            login: vi.fn(),
            logout: vi.fn(),
            clearSession,
          }}
        >
          <Routes>
            <Route path="/gantt/1" element={<ErrorState error={error} onRetry={onRetry} />} />
            <Route path="/login" element={<p>ログイン画面</p>} />
          </Routes>
        </AuthContext.Provider>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('ErrorState', () => {
  it('SESSION_REQUIREDはclearSessionを呼び、ログイン画面へリダイレクトして何も描画しない', async () => {
    const clearSession = vi.fn()
    const { container } = renderErrorState(new ApiError('SESSION_REQUIRED', 'x'), undefined, clearSession)
    await waitFor(() => expect(screen.getByText('ログイン画面')).not.toBe(null))
    expect(clearSession).toHaveBeenCalledTimes(1)
    expect(container.querySelector('[role="alert"]')).toBe(null)
  })

  it('NOT_FOUNDはメッセージを表示し、onRetry未指定なら再試行ボタンを出さない', () => {
    renderErrorState(new ApiError('NOT_FOUND', 'x'))
    expect(screen.getByRole('alert').textContent).toContain('公開が停止された可能性があります')
    expect(screen.queryByRole('button', { name: '再試行' })).toBe(null)
  })

  it('onRetryを指定すると再試行ボタンから呼べる', async () => {
    const onRetry = vi.fn()
    renderErrorState(new ApiError('NETWORK_ERROR', 'x'), onRetry)
    await userEvent.click(screen.getByRole('button', { name: '再試行' }))
    expect(onRetry).toHaveBeenCalledTimes(1)
  })

  it('ApiError以外のエラーは既定文言を表示する', () => {
    renderErrorState(new Error('unexpected'))
    expect(screen.getByRole('alert').textContent).toContain('エラーが発生しました。')
  })
})
