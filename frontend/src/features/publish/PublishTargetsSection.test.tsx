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

function makeGoalTargets(goalId: number, goalName: string, overrides: Partial<Record<'gantt' | 'vocab', object>> = {}) {
  return [
    makePublishTarget({
      target_type: 'GANTT',
      local_id: goalId,
      goal_id: goalId,
      label: goalName,
      ...overrides.gantt,
    }),
    makePublishTarget({
      target_type: 'VOCAB',
      local_id: goalId + 1000,
      goal_id: goalId,
      label: `${goalName}の単語帳`,
      ...overrides.vocab,
    }),
  ]
}

describe('PublishTargetsSection', () => {
  it('shows the empty message when there are no candidates', () => {
    renderWithProviders(<PublishTargetsSection targets={[]} />)
    expect(screen.getByText(t('publish.targets.emptyList'))).toBeTruthy()
  })

  it('shows one row per goal in the goal list, not one row per target', () => {
    renderWithProviders(<PublishTargetsSection targets={makeGoalTargets(1, '資格A')} />)

    expect(screen.getByText('資格A')).toBeTruthy()
    expect(screen.queryByText(t('publish.targets.ganttLabel'))).toBeNull()
    expect(screen.queryByText(t('publish.targets.vocabLabel'))).toBeNull()
  })

  it('opens the goal detail screen with both targets checked by default', async () => {
    const user = userEvent.setup()
    renderWithProviders(<PublishTargetsSection targets={makeGoalTargets(1, '資格A')} />)

    await user.click(screen.getByText('資格A'))

    expect(
      screen.getByText(t('publish.targets.detailTitle', { goalName: '資格A' })),
    ).toBeTruthy()
    const checkboxes = screen.getAllByRole<HTMLInputElement>('checkbox')
    expect(checkboxes).toHaveLength(2)
    expect(checkboxes.every((checkbox) => checkbox.checked)).toBe(true)
  })

  it('refuses to move to the confirm step with nothing selected', async () => {
    const user = userEvent.setup()
    renderWithProviders(<PublishTargetsSection targets={makeGoalTargets(1, '資格A')} />)

    await user.click(screen.getByText('資格A'))
    for (const checkbox of screen.getAllByRole('checkbox')) {
      await user.click(checkbox)
    }
    await user.click(screen.getByRole('button', { name: t('publish.targets.nextButton') }))

    expect(
      screen.queryByText(t('publish.targets.confirmTitle', { goalName: '資格A' })),
    ).toBeNull()
    expect(await screen.findByText(t('publish.targets.noSelection'))).toBeTruthy()
  })

  it('walks through goal list → detail → confirm → publish, then returns to the goal list', async () => {
    const user = userEvent.setup()
    renderWithProviders(<PublishTargetsSection targets={makeGoalTargets(1, '資格A')} />)

    await user.click(screen.getByText('資格A'))
    await user.click(screen.getByRole('button', { name: t('publish.targets.nextButton') }))

    expect(
      screen.getByText(t('publish.targets.confirmTitle', { goalName: '資格A' })),
    ).toBeTruthy()

    await user.click(screen.getByRole('button', { name: t('publish.targets.publishButton') }))

    await waitFor(() =>
      expect(publishTargets).toHaveBeenCalledWith([
        { target_type: 'GANTT', local_id: 1 },
        { target_type: 'VOCAB', local_id: 1001 },
      ]),
    )
    await waitFor(() => expect(screen.getByText('資格A')).toBeTruthy())
    expect(screen.queryByRole('checkbox')).toBeNull()
  })

  it('can go back from the confirm step without publishing, keeping the selection', async () => {
    const user = userEvent.setup()
    renderWithProviders(<PublishTargetsSection targets={makeGoalTargets(1, '資格A')} />)

    await user.click(screen.getByText('資格A'))
    await user.click(screen.getAllByRole('checkbox')[0])
    await user.click(screen.getByRole('button', { name: t('publish.targets.nextButton') }))
    await user.click(screen.getByRole('button', { name: t('publish.targets.backButton') }))

    expect(
      screen.getByText(t('publish.targets.detailTitle', { goalName: '資格A' })),
    ).toBeTruthy()
    expect(publishTargets).not.toHaveBeenCalled()
    // 確認画面から戻っても選択状態は保持される（test-coverage-reviewerレビュー2026-11-29で
    // 未検証だった観点）。
    const checkboxes = screen.getAllByRole<HTMLInputElement>('checkbox')
    expect(checkboxes[0].checked).toBe(false)
    expect(checkboxes[1].checked).toBe(true)
  })

  it('can go back from the detail screen to the goal list without publishing', async () => {
    const user = userEvent.setup()
    renderWithProviders(<PublishTargetsSection targets={makeGoalTargets(1, '資格A')} />)

    await user.click(screen.getByText('資格A'))
    await user.click(screen.getByRole('button', { name: t('publish.targets.detailBackButton') }))

    expect(screen.getByText(t('publish.targets.selectGoalPrompt'))).toBeTruthy()
  })

  it('stops publishing a target from the goal detail screen', async () => {
    const user = userEvent.setup()
    const targets = makeGoalTargets(1, '資格A', { vocab: { is_published: true } })
    renderWithProviders(<PublishTargetsSection targets={targets} />)

    await user.click(screen.getByText('資格A'))
    await user.click(screen.getByRole('button', { name: t('publish.targets.stopButton') }))

    await waitFor(() => expect(unpublishTarget).toHaveBeenCalledWith('VOCAB', 1001))
  })

  it('syncs all published targets', async () => {
    const user = userEvent.setup()
    renderWithProviders(
      <PublishTargetsSection targets={makeGoalTargets(1, '資格A', { gantt: { is_published: true } })} />,
    )

    await user.click(screen.getByRole('button', { name: t('publish.targets.syncAllButton') }))

    await waitFor(() => expect(syncAllPublished).toHaveBeenCalled())
  })

  it('imports web answers and shows the result toast', async () => {
    const user = userEvent.setup()
    importRemoteAnswers.mockResolvedValue({ imported_count: 3, skipped_count: 1 })
    renderWithProviders(<PublishTargetsSection targets={makeGoalTargets(1, '資格A')} />)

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
    renderWithProviders(<PublishTargetsSection targets={makeGoalTargets(1, '資格A')} />)

    await user.click(screen.getByText('資格A'))
    await user.click(screen.getByRole('button', { name: t('publish.targets.nextButton') }))
    await user.click(screen.getByRole('button', { name: t('publish.targets.publishButton') }))

    expect(await screen.findByText(t('errors.PUBLISH_NOT_CONNECTED'))).toBeTruthy()
    expect(
      screen.getByText(t('publish.targets.confirmTitle', { goalName: '資格A' })),
    ).toBeTruthy()
  })
})
