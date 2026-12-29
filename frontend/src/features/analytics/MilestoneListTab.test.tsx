/** 分析画面「節目の記録」タブ。専用テストが無かったため新規に追加する
 * （2026-12-29、コードレビュー指摘）。 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import { t, dateTimeLocaleTag } from '../../locales/t'
import { apiErrorMessage } from '../../api/client'
import { renderWithProviders } from '../../test/renderWithProviders'
import { MilestoneListTab } from './MilestoneListTab'

const listMilestones = vi.hoisted(() => vi.fn())
vi.mock('../../api/milestones', async () => {
  const actual = await vi.importActual<typeof import('../../api/milestones')>('../../api/milestones')
  return { ...actual, listMilestones }
})

describe('MilestoneListTab', () => {
  beforeEach(() => {
    listMilestones.mockReset()
  })

  it('shows the loading message while fetching', () => {
    listMilestones.mockReturnValue(new Promise(() => {}))
    renderWithProviders(<MilestoneListTab goalId={1} category="EXAM" />)

    expect(screen.getByText(t('common.loading'))).toBeDefined()
  })

  it('shows the error message when fetching fails', async () => {
    const error = new Error('取得失敗')
    listMilestones.mockRejectedValue(error)
    renderWithProviders(<MilestoneListTab goalId={1} category="EXAM" />)

    expect(await screen.findByText(apiErrorMessage(error))).toBeDefined()
  })

  it('shows the empty message when there are no milestones', async () => {
    listMilestones.mockResolvedValue([])
    renderWithProviders(<MilestoneListTab goalId={1} category="EXAM" />)

    expect(await screen.findByText(t('milestone.list.empty'))).toBeDefined()
  })

  it('lists each achievement with its message and achieved date', async () => {
    const achievedAt = '2026-12-01T09:00:00'
    listMilestones.mockResolvedValue([
      {
        id: 1,
        goal_id: 1,
        milestone_type: 'CONSECUTIVE_DAYS',
        milestone_key: '7',
        achieved_at: achievedAt,
        celebrated_at: null,
      },
    ])
    renderWithProviders(<MilestoneListTab goalId={1} category="EXAM" />)

    expect(
      await screen.findByText(t('milestone.message.consecutiveDays', { count: 7 })),
    ).toBeDefined()
    expect(
      screen.getByText(
        t('milestone.list.achievedAt', {
          date: new Date(achievedAt).toLocaleString(dateTimeLocaleTag()),
        }),
      ),
    ).toBeDefined()
  })
})
