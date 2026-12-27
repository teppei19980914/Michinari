import type { GoalRead } from '../../api/goals'

type GoalStatus = GoalRead['status']

/**
 * 分析タブの状態フィルタの選択肢。アーカイブ（`archived_at`）はstatusとは独立した可視性
 * フラグだが（仕様書7.1.1）、本フィルタ上は他のstatusと並ぶ1つの選択肢として扱う。
 */
export type AnalyticsStatusFilter = GoalStatus | 'ARCHIVED'

/** フィルタの選択肢一覧（表示順）。UIのチェックボックス描画・ja/en.jsonのキー列挙に用いる。
 * 下書き（DRAFT）は実績・記録が1件も存在せずどのタブを開いても空になるため選択肢に含めない。 */
export const ANALYTICS_STATUS_FILTER_OPTIONS: readonly AnalyticsStatusFilter[] = [
  'ACTIVE',
  'PAUSED',
  'CLOSED_WITH_RESULT',
  'CLOSED_WITHOUT_RESULT',
  'ARCHIVED',
]

/** 分析タブの状態フィルタの既定値。ダッシュボード・カレンダー・日次報告（useGoalReportTabs）
 * と同じく着手中（ACTIVE）のみを初期表示する（2026-12、利用者方針）。 */
export const DEFAULT_ANALYTICS_STATUS_FILTER: ReadonlySet<AnalyticsStatusFilter> = new Set([
  'ACTIVE',
])

/** 状態フィルタの選択肢のロケールキーを返す（`goals.status.ts`のgoalStatusLabelKeyと同じ
 * 動的キー方式）。種別非依存の汎用文言のため`goals.status.*`とは別キーに置く。 */
export function analyticsStatusFilterLabelKey(filter: AnalyticsStatusFilter): string {
  return `analytics.statusFilter.${filter}`
}

/**
 * 分析画面（SC-09）の目標タブに並べる目標を選ぶ（仕様書6.8）。
 *
 * 2026-12改訂：日次報告・カレンダー・ダッシュボード（useGoalReportTabs）と同じく既定は着手中
 * （ACTIVE）のみに限定する。ただし分析はクローズ済み目標の振り返りにも用いるため、利用者が
 * 状態フィルタ（selectedStatuses）で他の状態を任意に追加表示できる（旧仕様はACTIVE以外の
 * status全てを既定表示していたが、過去の振り返り用途は頻度が低いためオプトイン化した）。
 *
 * - 下書き（DRAFT）：常に除外する（選択肢にも含めない。上記の理由）
 * - アーカイブ済み（archived_at !== null）：一覧から非表示にするための状態のため
 *   （要件定義書R-61）。`selectedStatuses`に`'ARCHIVED'`が含まれる場合のみ、status を問わず
 *   表示する（含まれない場合は、statusがフィルタに一致していても非表示。目標一覧6.15と同じ
 *   「アーカイブが最優先」の扱い）
 */
export function selectableAnalyticsGoals(
  goals: GoalRead[],
  selectedStatuses: ReadonlySet<AnalyticsStatusFilter> = DEFAULT_ANALYTICS_STATUS_FILTER,
): GoalRead[] {
  return goals.filter((goal) => {
    if (goal.status === 'DRAFT') {
      return false
    }
    if (goal.archived_at !== null) {
      return selectedStatuses.has('ARCHIVED')
    }
    return selectedStatuses.has(goal.status)
  })
}
