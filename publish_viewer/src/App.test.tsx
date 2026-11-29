import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { App } from './App'
import * as authApi from './api/auth'
import * as viewApi from './api/view'

vi.mock('./api/auth')
vi.mock('./api/view')

beforeEach(() => {
  window.history.pushState({}, '', '/')
})

afterEach(() => {
  window.history.pushState({}, '', '/')
})

describe('App', () => {
  it('未ログインならログイン画面を表示する', async () => {
    vi.mocked(authApi.fetchSession).mockRejectedValue(new Error('401'))
    render(<App />)
    expect(await screen.findByRole('heading', { name: 'ログイン' })).not.toBe(null)
  })

  it('ログイン済みなら公開物一覧画面を表示する', async () => {
    vi.mocked(authApi.fetchSession).mockResolvedValue({
      account: { id: 1, username: 'alice', created_at: '2026-01-01T00:00:00Z' },
      csrf_token: 'csrf-1',
    })
    vi.mocked(viewApi.listGanttSnapshots).mockResolvedValue([])
    vi.mocked(viewApi.listVocabDecks).mockResolvedValue([])
    render(<App />)
    await waitFor(() => expect(screen.getByText('公開物一覧')).not.toBe(null))
  })
})
