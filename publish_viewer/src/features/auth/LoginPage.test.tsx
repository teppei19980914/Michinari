import { describe, expect, it, vi } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route, Routes } from 'react-router-dom'
import { LoginPage } from './LoginPage'
import { ApiError } from '../../api/client'
import { renderWithProviders } from '../../test/renderWithProviders'

function renderLoginPage(login: () => Promise<void>, status: 'authenticated' | 'unauthenticated' = 'unauthenticated') {
  return renderWithProviders(
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/" element={<p>一覧画面</p>} />
    </Routes>,
    { initialEntries: ['/login'], auth: { status, login } },
  )
}

describe('LoginPage', () => {
  it('既にログイン済みなら一覧画面へリダイレクトする', () => {
    renderLoginPage(vi.fn(), 'authenticated')
    expect(screen.getByText('一覧画面')).not.toBe(null)
  })

  it('ログインに成功すると一覧画面へ遷移する', async () => {
    const login = vi.fn().mockResolvedValue(undefined)
    renderLoginPage(login)

    await userEvent.type(screen.getByLabelText('ユーザー名'), 'alice')
    await userEvent.type(screen.getByLabelText('パスワード'), 'password')
    await userEvent.click(screen.getByRole('button', { name: 'ログイン' }))

    expect(login).toHaveBeenCalledWith('alice', 'password')
    await waitFor(() => expect(screen.getByText('一覧画面')).not.toBe(null))
  })

  it('送信中はボタンの文言が変わり操作できない', async () => {
    let resolveLogin: () => void = () => {}
    const login = vi.fn().mockImplementation(
      () =>
        new Promise<void>((resolve) => {
          resolveLogin = resolve
        }),
    )
    renderLoginPage(login)

    await userEvent.type(screen.getByLabelText('ユーザー名'), 'alice')
    await userEvent.type(screen.getByLabelText('パスワード'), 'password')
    await userEvent.click(screen.getByRole('button', { name: 'ログイン' }))

    const submittingButton = (await screen.findByRole('button', {
      name: 'ログイン中…',
    })) as HTMLButtonElement
    expect(submittingButton.disabled).toBe(true)
    resolveLogin()
  })

  it('ログインに失敗するとエラー文言を表示する', async () => {
    const login = vi.fn().mockRejectedValue(new ApiError('INVALID_CREDENTIALS', 'invalid'))
    renderLoginPage(login)

    await userEvent.type(screen.getByLabelText('ユーザー名'), 'alice')
    await userEvent.type(screen.getByLabelText('パスワード'), 'wrong')
    await userEvent.click(screen.getByRole('button', { name: 'ログイン' }))

    expect(await screen.findByText('ユーザー名またはパスワードが正しくありません。')).not.toBe(null)
    expect(screen.getByRole('button', { name: 'ログイン' })).not.toBe(null)
  })
})
