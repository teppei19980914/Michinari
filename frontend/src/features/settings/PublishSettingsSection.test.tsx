import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, screen } from '@testing-library/react'
import { t } from '../../locales/t'
import { renderWithProviders } from '../../test/renderWithProviders'
import { makePublishConnection, makePublishHistory, makePublishTarget } from '../../test/fixtures'
import { ApiError } from '../../api/client'
import { PublishSettingsSection } from './PublishSettingsSection'

const getPublishConnection = vi.hoisted(() => vi.fn())
const listPublishTargets = vi.hoisted(() => vi.fn())
const listPublishHistory = vi.hoisted(() => vi.fn())
vi.mock('../../api/publish', async () => {
  const actual = await vi.importActual<typeof import('../../api/publish')>('../../api/publish')
  return { ...actual, getPublishConnection, listPublishTargets, listPublishHistory }
})

beforeEach(() => {
  vi.clearAllMocks()
  getPublishConnection.mockResolvedValue(makePublishConnection({ connected: false }))
  listPublishTargets.mockResolvedValue([])
  listPublishHistory.mockResolvedValue([])
})

afterEach(() => {
  cleanup()
})

describe('PublishSettingsSection', () => {
  it('shows a loading state before the queries resolve', () => {
    getPublishConnection.mockReturnValue(new Promise(() => {}))
    renderWithProviders(<PublishSettingsSection />)
    expect(screen.getByText(t('common.loading'))).toBeTruthy()
  })

  it('shows an error state when a query fails', async () => {
    getPublishConnection.mockRejectedValue(new ApiError('NETWORK_ERROR', 'fail'))
    renderWithProviders(<PublishSettingsSection />)
    expect(await screen.findByText(t('errors.NETWORK_ERROR'))).toBeTruthy()
  })

  it('shows an error state when the targets query fails', async () => {
    listPublishTargets.mockRejectedValue(new ApiError('NETWORK_ERROR', 'fail'))
    renderWithProviders(<PublishSettingsSection />)
    expect(await screen.findByText(t('errors.NETWORK_ERROR'))).toBeTruthy()
  })

  it('shows an error state when the history query fails', async () => {
    listPublishHistory.mockRejectedValue(new ApiError('NETWORK_ERROR', 'fail'))
    renderWithProviders(<PublishSettingsSection />)
    expect(await screen.findByText(t('errors.NETWORK_ERROR'))).toBeTruthy()
  })

  it('only shows the connection section when not connected', async () => {
    renderWithProviders(<PublishSettingsSection />)
    expect(await screen.findByText(t('publish.connection.title'))).toBeTruthy()
    expect(screen.queryByText(t('publish.targets.title'))).toBeNull()
    expect(screen.queryByText(t('publish.history.title'))).toBeNull()
  })

  it('shows targets and history once connected', async () => {
    getPublishConnection.mockResolvedValue(makePublishConnection({ connected: true }))
    listPublishTargets.mockResolvedValue([makePublishTarget()])
    listPublishHistory.mockResolvedValue([makePublishHistory()])

    renderWithProviders(<PublishSettingsSection />)

    expect(await screen.findByText(t('publish.targets.title'))).toBeTruthy()
    expect(screen.getByText(t('publish.history.title'))).toBeTruthy()
  })
})
