import { describe, expect, it, vi } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route, Routes } from 'react-router-dom'
import { Layout } from './Layout'
import { renderWithProviders } from '../test/renderWithProviders'

describe('Layout', () => {
  it('タイトルと子要素を描画し、ログアウトボタンでlogoutを呼んでログイン画面へ遷移する', async () => {
    const logout = vi.fn().mockResolvedValue(undefined)
    renderWithProviders(
      <Routes>
        <Route
          path="/"
          element={
            <Layout>
              <p>本文</p>
            </Layout>
          }
        />
        <Route path="/login" element={<p>ログイン画面</p>} />
      </Routes>,
      { auth: { logout } },
    )

    expect(screen.getByText('ミチナリ 公開ビューア')).not.toBe(null)
    expect(screen.getByText('本文')).not.toBe(null)

    await userEvent.click(screen.getByRole('button', { name: 'ログアウト' }))

    expect(logout).toHaveBeenCalledTimes(1)
    await waitFor(() => expect(screen.getByText('ログイン画面')).not.toBe(null))
  })
})
