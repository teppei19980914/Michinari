import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { t } from '../../locales/t'
import { renderWithProviders } from '../../test/renderWithProviders'
import { makePublishConnection } from '../../test/fixtures'
import { ApiError } from '../../api/client'
import { PublishConnectionSection } from './PublishConnectionSection'

const createPublishAccount = vi.hoisted(() => vi.fn())
const loginPublishAccount = vi.hoisted(() => vi.fn())
const disconnectPublish = vi.hoisted(() => vi.fn())
vi.mock('../../api/publish', () => ({
  createPublishAccount,
  loginPublishAccount,
  disconnectPublish,
}))

beforeEach(() => {
  vi.clearAllMocks()
  createPublishAccount.mockResolvedValue(makePublishConnection({ connected: true }))
  loginPublishAccount.mockResolvedValue(makePublishConnection({ connected: true }))
  disconnectPublish.mockResolvedValue(undefined)
})

afterEach(() => {
  cleanup()
})

describe('PublishConnectionSection (disconnected)', () => {
  it('creates a new account with the entered fields', async () => {
    const user = userEvent.setup()
    renderWithProviders(
      <PublishConnectionSection connection={makePublishConnection({ connected: false })} />,
    )

    await user.type(
      screen.getByLabelText(t('publish.connection.serverUrlLabel')),
      'https://publish.example.test',
    )
    await user.type(screen.getByLabelText(t('publish.connection.usernameLabel')), 'alice')
    await user.type(screen.getByLabelText(t('publish.connection.passwordLabel')), 'password123')
    await user.click(
      screen.getByRole('button', { name: t('publish.connection.createAccountButton') }),
    )

    await waitFor(() =>
      expect(createPublishAccount).toHaveBeenCalledWith(
        'https://publish.example.test',
        'alice',
        'password123',
      ),
    )
  })

  it('logs in to an existing account', async () => {
    const user = userEvent.setup()
    renderWithProviders(
      <PublishConnectionSection connection={makePublishConnection({ connected: false })} />,
    )

    await user.type(screen.getByLabelText(t('publish.connection.usernameLabel')), 'bob')
    await user.type(screen.getByLabelText(t('publish.connection.passwordLabel')), 'password123')
    await user.click(screen.getByRole('button', { name: t('publish.connection.loginButton') }))

    await waitFor(() => expect(loginPublishAccount).toHaveBeenCalledWith('', 'bob', 'password123'))
  })

  it('shows an error toast when the connection attempt fails', async () => {
    const user = userEvent.setup()
    createPublishAccount.mockRejectedValue(
      new ApiError('PUBLISH_USERNAME_ALREADY_EXISTS', 'taken'),
    )
    renderWithProviders(
      <PublishConnectionSection connection={makePublishConnection({ connected: false })} />,
    )

    await user.type(screen.getByLabelText(t('publish.connection.passwordLabel')), 'password123')
    await user.click(
      screen.getByRole('button', { name: t('publish.connection.createAccountButton') }),
    )

    expect(await screen.findByText(t('errors.PUBLISH_USERNAME_ALREADY_EXISTS'))).toBeTruthy()
    // 失敗時もパスワードを画面状態に残さない（secret-reviewerレビュー、成功時と同様の扱い）。
    expect(
      screen.getByLabelText<HTMLInputElement>(t('publish.connection.passwordLabel')).value,
    ).toBe('')
  })
})

describe('PublishConnectionSection (connected)', () => {
  it('shows who is connected and where', () => {
    renderWithProviders(
      <PublishConnectionSection
        connection={makePublishConnection({
          connected: true,
          username: 'alice',
          server_url: 'https://publish.example.test',
        })}
      />,
    )

    expect(
      screen.getByText(
        t('publish.connection.connectedAs', {
          username: 'alice',
          serverUrl: 'https://publish.example.test',
        }),
      ),
    ).toBeTruthy()
  })

  it('disconnects after the user confirms', async () => {
    const user = userEvent.setup()
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    renderWithProviders(
      <PublishConnectionSection connection={makePublishConnection({ connected: true })} />,
    )

    await user.click(screen.getByRole('button', { name: t('publish.connection.disconnectButton') }))

    await waitFor(() => expect(disconnectPublish).toHaveBeenCalled())
  })

  it('does not disconnect when the user cancels the confirmation', async () => {
    const user = userEvent.setup()
    vi.spyOn(window, 'confirm').mockReturnValue(false)
    renderWithProviders(
      <PublishConnectionSection connection={makePublishConnection({ connected: true })} />,
    )

    await user.click(screen.getByRole('button', { name: t('publish.connection.disconnectButton') }))

    expect(disconnectPublish).not.toHaveBeenCalled()
  })
})
