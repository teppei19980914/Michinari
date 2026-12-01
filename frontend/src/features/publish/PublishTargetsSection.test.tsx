import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { t } from '../../locales/t'
import { renderWithProviders } from '../../test/renderWithProviders'
import { makePublishTarget } from '../../test/fixtures'
import { ApiError } from '../../api/client'
import { PublishTargetsSection } from './PublishTargetsSection'

const publishTargets = vi.hoisted(() => vi.fn())
const unpublishTarget = vi.hoisted(() => vi.fn())
const syncAllPublished = vi.hoisted(() => vi.fn())
const importRemoteAnswers = vi.hoisted(() => vi.fn())
vi.mock('../../api/publish', () => ({
  publishTargets,
  unpublishTarget,
  syncAllPublished,
  importRemoteAnswers,
}))

beforeEach(() => {
  vi.clearAllMocks()
  publishTargets.mockResolvedValue([])
  unpublishTarget.mockResolvedValue(undefined)
  syncAllPublished.mockResolvedValue([])
  importRemoteAnswers.mockResolvedValue({ imported_count: 0, skipped_count: 0 })
})

afterEach(() => {
  cleanup()
})

describe('PublishTargetsSection', () => {
  it('shows the empty message when there are no candidates', () => {
    renderWithProviders(<PublishTargetsSection targets={[]} />)
    expect(screen.getByText(t('publish.targets.emptyList'))).toBeTruthy()
  })

  it('refuses to move to the confirm step with nothing selected', async () => {
    const user = userEvent.setup()
    renderWithProviders(
      <PublishTargetsSection targets={[makePublishTarget({ label: '資格A' })]} />,
    )

    await user.click(screen.getByRole('button', { name: t('publish.targets.nextButton') }))

    expect(screen.queryByText(t('publish.targets.confirmTitle'))).toBeNull()
    expect(await screen.findByText(t('publish.targets.noSelection'))).toBeTruthy()
  })

  it('walks through select → confirm → publish, then returns to the select step', async () => {
    const user = userEvent.setup()
    const target = makePublishTarget({ target_type: 'GANTT', local_id: 1, label: '資格A' })
    renderWithProviders(<PublishTargetsSection targets={[target]} />)

    await user.click(screen.getByRole('checkbox'))
    await user.click(screen.getByRole('button', { name: t('publish.targets.nextButton') }))

    expect(screen.getByText(t('publish.targets.confirmTitle'))).toBeTruthy()
    expect(screen.getByText('資格A')).toBeTruthy()

    await user.click(screen.getByRole('button', { name: t('publish.targets.publishButton') }))

    await waitFor(() =>
      expect(publishTargets).toHaveBeenCalledWith([{ target_type: 'GANTT', local_id: 1 }]),
    )
    await waitFor(() =>
      expect(screen.queryByText(t('publish.targets.confirmTitle'))).toBeNull(),
    )
  })

  it('can go back from the confirm step without publishing', async () => {
    const user = userEvent.setup()
    renderWithProviders(
      <PublishTargetsSection targets={[makePublishTarget({ label: '資格A' })]} />,
    )

    await user.click(screen.getByRole('checkbox'))
    await user.click(screen.getByRole('button', { name: t('publish.targets.nextButton') }))
    await user.click(screen.getByRole('button', { name: t('publish.targets.backButton') }))

    expect(screen.getByText(t('publish.targets.selectPrompt'))).toBeTruthy()
    expect(publishTargets).not.toHaveBeenCalled()
    // 確認画面から戻っても選択状態は保持される（test-coverage-reviewerレビュー2026-11-29で
    // 未検証だった観点）。
    expect(screen.getByRole<HTMLInputElement>('checkbox').checked).toBe(true)
  })

  it('stops publishing a target', async () => {
    const user = userEvent.setup()
    const target = makePublishTarget({ target_type: 'VOCAB', local_id: 2, is_published: true })
    renderWithProviders(<PublishTargetsSection targets={[target]} />)

    await user.click(screen.getByRole('button', { name: t('publish.targets.stopButton') }))

    await waitFor(() => expect(unpublishTarget).toHaveBeenCalledWith('VOCAB', 2))
  })

  it('syncs all published targets', async () => {
    const user = userEvent.setup()
    renderWithProviders(
      <PublishTargetsSection targets={[makePublishTarget({ is_published: true })]} />,
    )

    await user.click(screen.getByRole('button', { name: t('publish.targets.syncAllButton') }))

    await waitFor(() => expect(syncAllPublished).toHaveBeenCalled())
  })

  it('imports web answers and shows the result toast', async () => {
    const user = userEvent.setup()
    importRemoteAnswers.mockResolvedValue({ imported_count: 3, skipped_count: 1 })
    renderWithProviders(
      <PublishTargetsSection targets={[makePublishTarget({ is_published: true })]} />,
    )

    await user.click(
      screen.getByRole('button', { name: t('publish.targets.importAnswersButton') }),
    )

    await waitFor(() => expect(importRemoteAnswers).toHaveBeenCalled())
    expect(
      await screen.findByText(
        t('publish.targets.importAnswersSucceeded', { importedCount: 3, skippedCount: 1 }),
      ),
    ).toBeTruthy()
  })

  it('shows an error toast and keeps the confirm step when publishing fails', async () => {
    const user = userEvent.setup()
    publishTargets.mockRejectedValue(new ApiError('PUBLISH_NOT_CONNECTED', '未接続です'))
    renderWithProviders(
      <PublishTargetsSection targets={[makePublishTarget({ label: '資格A' })]} />,
    )

    await user.click(screen.getByRole('checkbox'))
    await user.click(screen.getByRole('button', { name: t('publish.targets.nextButton') }))
    await user.click(screen.getByRole('button', { name: t('publish.targets.publishButton') }))

    expect(await screen.findByText(t('errors.PUBLISH_NOT_CONNECTED'))).toBeTruthy()
    expect(screen.getByText(t('publish.targets.confirmTitle'))).toBeTruthy()
  })
})
