import { describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { AuthProvider } from './AuthContext'
import { useAuth } from './useAuth'
import * as authApi from '../../api/auth'

vi.mock('../../api/auth')

function Probe() {
  const auth = useAuth()
  return (
    <div>
      <span data-testid="status">{auth.status}</span>
      <span data-testid="username">{auth.account?.username ?? ''}</span>
      <span data-testid="csrf">{auth.csrfToken ?? ''}</span>
      <button onClick={() => auth.login('alice', 'password')}>login</button>
      <button onClick={() => auth.logout()}>logout</button>
    </div>
  )
}

describe('AuthProvider', () => {
  it('セッションCookieが有効ならauthenticatedになる', async () => {
    vi.mocked(authApi.fetchSession).mockResolvedValue({
      account: { id: 1, username: 'alice', created_at: '2026-01-01T00:00:00Z' },
      csrf_token: 'csrf-1',
    })
    render(
      <AuthProvider>
        <Probe />
      </AuthProvider>,
    )
    await waitFor(() => expect(screen.getByTestId('status').textContent).toBe('authenticated'))
    expect(screen.getByTestId('username').textContent).toBe('alice')
    expect(screen.getByTestId('csrf').textContent).toBe('csrf-1')
  })

  it('セッションが無効ならunauthenticatedになる', async () => {
    vi.mocked(authApi.fetchSession).mockRejectedValue(new Error('401'))
    render(
      <AuthProvider>
        <Probe />
      </AuthProvider>,
    )
    await waitFor(() => expect(screen.getByTestId('status').textContent).toBe('unauthenticated'))
  })

  it('loginに成功するとauthenticatedへ遷移する', async () => {
    vi.mocked(authApi.fetchSession).mockRejectedValue(new Error('401'))
    vi.mocked(authApi.login).mockResolvedValue({
      account: { id: 2, username: 'bob', created_at: '2026-01-01T00:00:00Z' },
      csrf_token: 'csrf-2',
    })
    render(
      <AuthProvider>
        <Probe />
      </AuthProvider>,
    )
    await waitFor(() => expect(screen.getByTestId('status').textContent).toBe('unauthenticated'))
    await userEvent.click(screen.getByRole('button', { name: 'login' }))
    await waitFor(() => expect(screen.getByTestId('status').textContent).toBe('authenticated'))
    expect(screen.getByTestId('username').textContent).toBe('bob')
  })

  it('csrfTokenが無い状態でlogoutしてもAPIを呼ばずunauthenticatedになる', async () => {
    vi.mocked(authApi.fetchSession).mockRejectedValue(new Error('401'))
    render(
      <AuthProvider>
        <Probe />
      </AuthProvider>,
    )
    await waitFor(() => expect(screen.getByTestId('status').textContent).toBe('unauthenticated'))
    await userEvent.click(screen.getByRole('button', { name: 'logout' }))
    expect(authApi.logout).not.toHaveBeenCalled()
    expect(screen.getByTestId('status').textContent).toBe('unauthenticated')
  })

  it('logoutAPIが失敗してもクライアント側はunauthenticatedになる', async () => {
    vi.mocked(authApi.fetchSession).mockResolvedValue({
      account: { id: 1, username: 'alice', created_at: '2026-01-01T00:00:00Z' },
      csrf_token: 'csrf-1',
    })
    vi.mocked(authApi.logout).mockRejectedValue(new Error('network'))
    render(
      <AuthProvider>
        <Probe />
      </AuthProvider>,
    )
    await waitFor(() => expect(screen.getByTestId('status').textContent).toBe('authenticated'))
    await userEvent.click(screen.getByRole('button', { name: 'logout' }))
    await waitFor(() => expect(screen.getByTestId('status').textContent).toBe('unauthenticated'))
    expect(authApi.logout).toHaveBeenCalledWith('csrf-1')
  })
})
