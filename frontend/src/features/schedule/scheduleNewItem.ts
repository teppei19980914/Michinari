import { columnKey, type ScheduleDraft, type ScheduleDraftItem } from './scheduleDraftTypes'

export type NewScheduleItemOverrides = Partial<
  Pick<
    ScheduleDraftItem,
    | 'title'
    | 'description'
    | 'plannedStartDate'
    | 'plannedEndDate'
    | 'status'
    | 'actualStartDate'
    | 'actualEndDate'
  >
>

/** 新規行の組み立て（既定値→上書き）。「行を追加」「下に挿入」とCSV一括登録
 * （開発Todo_スケジュール・ガントチャート_v1.1）の`appendRows`で共通する処理
 * （CODING_RULES.md①DRYの原則）。`useScheduleRowActions`から分離（1関数100行の上限）。 */
export function buildNewScheduleItem(
  columns: ScheduleDraft['columns'],
  today: string | null,
  tempKey: string,
  overrides: NewScheduleItemOverrides = {},
): ScheduleDraftItem {
  const baseDate = today ?? ''
  return {
    key: columnKey(null, tempKey),
    id: null,
    tempKey,
    title: '',
    description: null,
    plannedStartDate: baseDate,
    plannedEndDate: baseDate,
    status: 'NOT_STARTED',
    actualStartDate: null,
    actualEndDate: null,
    cells: Object.fromEntries(columns.map((column) => [column.key, ''])),
    ...overrides,
  }
}
