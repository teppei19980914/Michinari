import type { ScheduleDraftItem } from './scheduleDraftTypes'

/** ドラフトの作業項目をガント座標計算用の入力形式に変換する（`schedule-gantt-shared`の
 * 関数群が要求するスネークケースの入力形）。`useScheduleHolidays`・`ScheduleGanttPanel`の
 * 両方で使うため分離（DRYの原則）。 */
export function toGanttItems(items: ScheduleDraftItem[]) {
  return items.map((item) => ({
    status: item.status,
    planned_start_date: item.plannedStartDate,
    planned_end_date: item.plannedEndDate,
    actual_start_date: item.actualStartDate,
    actual_end_date: item.actualEndDate,
  }))
}

/** ガントの座標に影響する値（予定・実績日・状況）だけを連結した文字列。作業項目名・
 * 作業内容・追加列の値のような無関係な入力のたびに座標を再計算しないための
 * `useMemo`の依存値（パフォーマンスレビュー指摘、`items`は毎回新しい配列になるため
 * 参照比較ではメモ化できない）。 */
export function ganttRelevantSignature(items: ScheduleDraftItem[]): string {
  return items
    .map((item) =>
      [
        item.key,
        item.status,
        item.plannedStartDate,
        item.plannedEndDate,
        item.actualStartDate,
        item.actualEndDate,
      ].join('|'),
    )
    .join(';')
}
