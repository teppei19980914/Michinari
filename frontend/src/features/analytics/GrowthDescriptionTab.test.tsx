/** 分析画面「成長記述」タブ。未割り当てレガシー分の手動割り当てフローを含め、
 * 専用テストが無かったため新規に追加する（2026-12-29、コードレビュー指摘）。 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { t } from '../../locales/t'
import { apiErrorMessage } from '../../api/client'
import { renderWithProviders } from '../../test/renderWithProviders'
import { GOAL_ID, makeGoal } from '../../test/fixtures'
import { GrowthDescriptionTab } from './GrowthDescriptionTab'

const getGrowthDescriptions = vi.hoisted(() => vi.fn())
const assignGrowthDescriptionGoal = vi.hoisted(() => vi.fn())
vi.mock('../../api/analytics', async () => {
  const actual = await vi.importActual<typeof import('../../api/analytics')>('../../api/analytics')
  return { ...actual, getGrowthDescriptions, assignGrowthDescriptionGoal }
})

const OTHER_EXAM_GOAL_ID = GOAL_ID + 1
const READING_GOAL_ID = GOAL_ID + 2

function makeGoals() {
  return [
    makeGoal({ id: GOAL_ID, category: 'EXAM', name: '資格A' }),
    makeGoal({ id: OTHER_EXAM_GOAL_ID, category: 'EXAM', name: '資格B' }),
    makeGoal({ id: READING_GOAL_ID, category: 'READING', name: '読書A' }),
  ]
}

describe('GrowthDescriptionTab', () => {
  beforeEach(() => {
    getGrowthDescriptions.mockReset()
    assignGrowthDescriptionGoal.mockReset()
  })

  it('shows the loading message while fetching', () => {
    getGrowthDescriptions.mockReturnValue(new Promise(() => {}))
    renderWithProviders(<GrowthDescriptionTab goalId={GOAL_ID} goals={makeGoals()} />)

    expect(screen.getByText(t('common.loading'))).toBeDefined()
  })

  it('shows the error message when fetching fails', async () => {
    const error = new Error('取得失敗')
    getGrowthDescriptions.mockRejectedValue(error)
    renderWithProviders(<GrowthDescriptionTab goalId={GOAL_ID} goals={makeGoals()} />)

    expect(await screen.findByText(apiErrorMessage(error))).toBeDefined()
  })

  it('shows the empty message when there are no entries', async () => {
    getGrowthDescriptions.mockResolvedValue([])
    renderWithProviders(<GrowthDescriptionTab goalId={GOAL_ID} goals={makeGoals()} />)

    expect(await screen.findByText(t('analytics.growthDescription.empty'))).toBeDefined()
  })

  it('lists each entry with its date and content, without an assign form when assigned', async () => {
    getGrowthDescriptions.mockResolvedValue([
      { message_id: 1, record_date: '2026-12-01', content: '継続して取り組めています', goal_id: GOAL_ID },
    ])
    renderWithProviders(<GrowthDescriptionTab goalId={GOAL_ID} goals={makeGoals()} />)

    expect(await screen.findByText('継続して取り組めています')).toBeDefined()
    expect(screen.getByText('2026-12-01')).toBeDefined()
    expect(screen.queryByText(t('analytics.growthDescription.unassignedLabel'))).toBe(null)
  })

  it('shows the assign form only for unassigned (goal_id: null) entries, offering goals of the same category', async () => {
    getGrowthDescriptions.mockResolvedValue([
      { message_id: 1, record_date: '2026-12-01', content: '未割り当ての記録', goal_id: null },
    ])
    renderWithProviders(<GrowthDescriptionTab goalId={GOAL_ID} goals={makeGoals()} />)

    await screen.findByText('未割り当ての記録')
    expect(screen.getByText(t('analytics.growthDescription.unassignedLabel'))).toBeDefined()
    expect(screen.getByRole('option', { name: '資格A' })).toBeDefined()
    expect(screen.getByRole('option', { name: '資格B' })).toBeDefined()
    expect(screen.queryByRole('option', { name: '読書A' })).toBe(null)
  })

  it('assigns the unassigned entry to the selected goal and refetches the list', async () => {
    const user = userEvent.setup()
    getGrowthDescriptions.mockResolvedValue([
      { message_id: 1, record_date: '2026-12-01', content: '未割り当ての記録', goal_id: null },
    ])
    assignGrowthDescriptionGoal.mockResolvedValue({
      message_id: 1,
      record_date: '2026-12-01',
      content: '未割り当ての記録',
      goal_id: OTHER_EXAM_GOAL_ID,
    })
    renderWithProviders(<GrowthDescriptionTab goalId={GOAL_ID} goals={makeGoals()} />)

    await screen.findByText('未割り当ての記録')
    await user.selectOptions(screen.getByRole('combobox'), String(OTHER_EXAM_GOAL_ID))
    await user.click(screen.getByText(t('analytics.growthDescription.assignButton')))

    await waitFor(() =>
      expect(assignGrowthDescriptionGoal).toHaveBeenCalledWith(1, { goal_id: OTHER_EXAM_GOAL_ID }),
    )
    await waitFor(() => expect(getGrowthDescriptions).toHaveBeenCalledTimes(2))
  })

  it('disables the assign button until a goal is selected', async () => {
    getGrowthDescriptions.mockResolvedValue([
      { message_id: 1, record_date: '2026-12-01', content: '未割り当ての記録', goal_id: null },
    ])
    renderWithProviders(<GrowthDescriptionTab goalId={GOAL_ID} goals={makeGoals()} />)

    await screen.findByText('未割り当ての記録')
    const assignButton = screen
      .getByText(t('analytics.growthDescription.assignButton'))
      .closest('button') as HTMLButtonElement
    expect(assignButton.disabled).toBe(true)
  })
})
