/** SC-09 分析（AnalyticsPage）の目標タブに並ぶ対象を状態フィルタで制御する挙動を固定する
 * 回帰テスト（2026-12、利用者方針：既定を他の3画面と同じACTIVE限定に変更）。
 *
 * 個々の分岐は selectableAnalyticsGoals.test.ts が担うため、ここでは「画面として既定表示が
 * ACTIVE限定になっているか」「チェックボックス操作で目標タブに反映されるか」に絞る。
 * タブ本体（品質推移等）の内容は各タブ自身のテストが担うため、ここでは最小限のスタブで
 * 描画を通すだけにする。 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { t } from '../locales/t'
import { renderWithProviders } from '../test/renderWithProviders'
import { GOAL_ID, makeGoal } from '../test/fixtures'
import { AnalyticsPage } from './AnalyticsPage'

const listGoals = vi.hoisted(() => vi.fn())
vi.mock('../api/goals', () => ({ listGoals }))

vi.mock('../api/analytics', () => ({
  getQualityAnalytics: vi.fn().mockResolvedValue({ materials: [] }),
  getGrowthDescriptions: vi.fn().mockResolvedValue([]),
  assignGrowthDescriptionGoal: vi.fn().mockResolvedValue(undefined),
  getReadingLogAnalytics: vi.fn().mockResolvedValue([]),
  getWorkLogAnalytics: vi.fn().mockResolvedValue([]),
  getQuizAccuracyAnalytics: vi.fn().mockResolvedValue({ trend: [], weak_themes: [] }),
  getMoodAnalytics: vi.fn().mockResolvedValue([]),
}))

const ACTIVE_GOAL_NAME = '進行中の目標'
const PAUSED_GOAL_NAME = '一時停止の目標'
const ARCHIVED_GOAL_NAME = 'アーカイブ済みの目標'

const PAUSED_GOAL_ID = GOAL_ID + 1
const ARCHIVED_GOAL_ID = GOAL_ID + 2

function makeGoals() {
  return [
    makeGoal({ id: GOAL_ID, name: ACTIVE_GOAL_NAME, status: 'ACTIVE' }),
    makeGoal({ id: PAUSED_GOAL_ID, name: PAUSED_GOAL_NAME, status: 'PAUSED' }),
    makeGoal({
      id: ARCHIVED_GOAL_ID,
      name: ARCHIVED_GOAL_NAME,
      status: 'PAUSED',
      archived_at: '2026-09-01T00:00:00',
    }),
  ]
}

async function renderPage() {
  listGoals.mockResolvedValue(makeGoals())
  const result = renderWithProviders(<AnalyticsPage />)
  // 目標タブのボタンは「カテゴリ ・ 目標名」を複数のテキストノードに分けて描画するため、
  // 部分一致（exact: false）で待つ（GoalTabBar.tsx参照）。
  await screen.findByText(ACTIVE_GOAL_NAME, { exact: false })
  return result
}

function statusCheckbox(status: 'ACTIVE' | 'PAUSED' | 'ARCHIVED') {
  return screen.getByRole('checkbox', { name: t(`analytics.statusFilter.${status}`) }) as HTMLInputElement
}

beforeEach(() => {
  vi.clearAllMocks()
})

afterEach(() => {
  cleanup()
})

describe('AnalyticsPage', () => {
  it('既定では着手中（ACTIVE）の目標のみ目標タブに表示する（一時停止・アーカイブ済みは出さない）', async () => {
    await renderPage()

    expect(screen.getByText(ACTIVE_GOAL_NAME, { exact: false })).toBeTruthy()
    expect(screen.queryByText(PAUSED_GOAL_NAME, { exact: false })).toBe(null)
    expect(screen.queryByText(ARCHIVED_GOAL_NAME, { exact: false })).toBe(null)
    expect(statusCheckbox('ACTIVE').checked).toBe(true)
    expect(statusCheckbox('PAUSED').checked).toBe(false)
  })

  it('「一時停止」を選択すると、一時停止中の目標（非アーカイブ）が目標タブに加わる', async () => {
    const user = userEvent.setup()
    await renderPage()

    await user.click(statusCheckbox('PAUSED'))

    await waitFor(() => expect(screen.getByText(PAUSED_GOAL_NAME, { exact: false })).toBeTruthy())
    expect(screen.queryByText(ARCHIVED_GOAL_NAME, { exact: false })).toBe(null)
  })

  it('「アーカイブ済み」を選択すると、状態を問わずアーカイブ済みの目標が加わりアーカイブ済みの旨を併記する', async () => {
    const user = userEvent.setup()
    await renderPage()

    await user.click(statusCheckbox('ARCHIVED'))

    await waitFor(() =>
      expect(screen.getByText(ARCHIVED_GOAL_NAME, { exact: false })).toBeTruthy(),
    )
    const archivedButton = screen.getByText(ARCHIVED_GOAL_NAME, { exact: false }).closest('button')
    expect(archivedButton?.textContent).toBe(
      `資格試験 ・ ${ARCHIVED_GOAL_NAME} ・ ${t('goals.list.archivedBadge')}`,
    )
  })

  it('全ての状態チェックを外すと目標が0件になり空メッセージを表示する', async () => {
    const user = userEvent.setup()
    await renderPage()

    await user.click(statusCheckbox('ACTIVE'))

    await waitFor(() => expect(screen.getByText(t('analytics.goalSelector.empty'))).toBeTruthy())
  })
})
