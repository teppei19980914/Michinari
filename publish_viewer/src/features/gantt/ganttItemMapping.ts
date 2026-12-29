import type { ScheduleGanttItemInput } from 'schedule-gantt-shared'
import type { GanttItem } from '../../api/view'
import { t } from '../../locales/t'

export type { GanttItem }

/** 項目名ラベル列（左端固定列）にマウスオーバーした際のtitle属性文言（利用者指摘：
 * 項目名だけでは作業内容・予定期間が分からない）。ローカル版の`Tooltip`コンポーネントは
 * 公開ビューアに無いため、`PublishGanttRow.delayTitle`と同じくブラウザ標準のtitle属性で
 * 簡易に表示する（D-06閲覧専用の範囲内）。 */
export function buildGanttLabelTitle(item: GanttItem): string {
  const descriptionText =
    item.description && item.description.trim() !== '' ? item.description : t('gantt.tooltip.noDescriptionText')

  return [
    item.title,
    t('gantt.tooltip.status', { status: t(`gantt.status.${item.status}`) }),
    t('gantt.tooltip.plannedPeriod', {
      start: item.planned_start_date,
      end: item.planned_end_date,
    }),
    t('gantt.tooltip.description', { text: descriptionText }),
  ].join('\n')
}

/** publish_serverのスキーマ（statusを検証しない生文字列、D-23・D-24）を、
 * `schedule-gantt-shared`が要求する型へ変換する。値そのものは常にローカル側が送った
 * 4値（NOT_STARTED/IN_PROGRESS/DONE/CANCELLED）のいずれかである前提（D-06、閲覧専用の
 * ため検証はローカル側の責務）。 */
export function toScheduleGanttItems(items: GanttItem[]): ScheduleGanttItemInput[] {
  return items.map((item) => ({
    status: item.status as ScheduleGanttItemInput['status'],
    planned_start_date: item.planned_start_date,
    planned_end_date: item.planned_end_date,
    actual_start_date: item.actual_start_date ?? null,
    actual_end_date: item.actual_end_date ?? null,
  }))
}
