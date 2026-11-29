import { describe, expect, it } from 'vitest'
import { screen } from '@testing-library/react'
import { Route, Routes } from 'react-router-dom'
import { AuthGuard } from './AuthGuard'
import { renderWithProviders } from '../../test/renderWithProviders'

function renderGuard(status: 'loading' | 'authenticated' | 'unauthenticated') {
  return renderWithProviders(
    <Routes>
      <Route
        path="/"
        element={
          <AuthGuard>
            <p>保護されたコンテンツ</p>
          </AuthGuard>
        }
      />
      <Route path="/login" element={<p>ログイン画面</p>} />
    </Routes>,
    { auth: { status } },
  )
}

describe('AuthGuard', () => {
  it('loading中は読み込み中の文言を表示する', () => {
    renderGuard('loading')
    expect(screen.getByRole('status').textContent).toContain('読み込み中')
  })

  it('unauthenticatedならログイン画面へリダイレクトする', () => {
    renderGuard('unauthenticated')
    expect(screen.getByText('ログイン画面')).not.toBe(null)
  })

  it('authenticatedなら子要素を描画する', () => {
    renderGuard('authenticated')
    expect(screen.getByText('保護されたコンテンツ')).not.toBe(null)
  })
})
