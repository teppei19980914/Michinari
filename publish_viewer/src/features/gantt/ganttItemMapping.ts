import type { ScheduleGanttItemInput } from 'schedule-gantt-shared'
import type { GanttItem } from '../../api/view'

export type { GanttItem }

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
