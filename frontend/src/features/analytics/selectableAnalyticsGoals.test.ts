import { describe, expect, it } from 'vitest'
import type { GoalRead } from '../../api/goals'
import {
  ANALYTICS_STATUS_FILTER_OPTIONS,
  DEFAULT_ANALYTICS_STATUS_FILTER,
  analyticsStatusFilterLabelKey,
  selectableAnalyticsGoals,
} from './selectableAnalyticsGoals'

function makeGoal(id: number, overrides: Partial<GoalRead> = {}): GoalRead {
  return {
    id,
    category: 'EXAM',
    name: `目標${id}`,
    start_date: '2026-01-01',
    status: 'ACTIVE',
    memo: null,
    activated_at: null,
    closed_at: null,
    archived_at: null,
    resumed_at: null,
    available_operations: [],
    is_achieved: false,
    ...overrides,
  }
}

describe('selectableAnalyticsGoals', () => {
  it('既定（引数省略）では着手中（ACTIVE）のみを残す（ダッシュボード等と同じ既定、2026-12改訂）', () => {
    const goals = [makeGoal(1, { status: 'ACTIVE' }), makeGoal(2, { status: 'PAUSED' })]
    expect(selectableAnalyticsGoals(goals).map((goal) => goal.id)).toEqual([1])
  })

  it('DEFAULT_ANALYTICS_STATUS_FILTERを明示してもACTIVEのみを残す', () => {
    const goals = [makeGoal(1, { status: 'ACTIVE' }), makeGoal(2, { status: 'PAUSED' })]
    expect(
      selectableAnalyticsGoals(goals, DEFAULT_ANALYTICS_STATUS_FILTER).map((goal) => goal.id),
    ).toEqual([1])
  })

  it('selectedStatusesに含めた状態の目標を残す（一時停止を追加表示）', () => {
    const goals = [makeGoal(1, { status: 'ACTIVE' }), makeGoal(2, { status: 'PAUSED' })]
    expect(
      selectableAnalyticsGoals(goals, new Set(['ACTIVE', 'PAUSED'])).map((goal) => goal.id),
    ).toEqual([1, 2])
  })

  it('クローズ済み（結果あり・結果なし）も選択すれば残せる（分析は振り返りにも用いるため）', () => {
    const goals = [
      makeGoal(1, { status: 'CLOSED_WITH_RESULT' }),
      makeGoal(2, { status: 'CLOSED_WITHOUT_RESULT' }),
    ]
    expect(
      selectableAnalyticsGoals(
        goals,
        new Set(['CLOSED_WITH_RESULT', 'CLOSED_WITHOUT_RESULT']),
      ).map((goal) => goal.id),
    ).toEqual([1, 2])
  })

  it('クローズ済みでも選択していない状態は除外する', () => {
    const goals = [makeGoal(1, { status: 'CLOSED_WITH_RESULT' })]
    expect(selectableAnalyticsGoals(goals, new Set(['ACTIVE']))).toEqual([])
  })

  it('下書き（DRAFT）はどの状態を選択していても除外する（記録が存在せず全タブが空になるため）', () => {
    const goals = [makeGoal(1, { status: 'DRAFT' })]
    expect(
      selectableAnalyticsGoals(goals, new Set(ANALYTICS_STATUS_FILTER_OPTIONS)),
    ).toEqual([])
  })

  it('アーカイブ済みはARCHIVEDを選択していなければ、statusが選択に含まれていても除外する（アーカイブが最優先）', () => {
    const goals = [makeGoal(1, { status: 'ACTIVE', archived_at: '2026-09-01T00:00:00' })]
    expect(selectableAnalyticsGoals(goals, new Set(['ACTIVE']))).toEqual([])
  })

  it('ARCHIVEDを選択すると、statusを問わずアーカイブ済みの目標を残す', () => {
    const goals = [
      makeGoal(1, { status: 'PAUSED', archived_at: '2026-09-01T00:00:00' }),
      makeGoal(2, { status: 'ACTIVE', archived_at: null }),
    ]
    expect(
      selectableAnalyticsGoals(goals, new Set(['ARCHIVED'])).map((goal) => goal.id),
    ).toEqual([1])
  })

  it('ARCHIVEDを選択していてもアーカイブ済みの下書きは除外する', () => {
    const goals = [makeGoal(1, { status: 'DRAFT', archived_at: '2026-09-01T00:00:00' })]
    expect(selectableAnalyticsGoals(goals, new Set(['ARCHIVED']))).toEqual([])
  })
})

describe('analyticsStatusFilterLabelKey', () => {
  it('状態ごとに analytics.statusFilter 配下のキーを返す', () => {
    expect(analyticsStatusFilterLabelKey('ACTIVE')).toBe('analytics.statusFilter.ACTIVE')
    expect(analyticsStatusFilterLabelKey('ARCHIVED')).toBe('analytics.statusFilter.ARCHIVED')
  })
})
