import { t } from '../../locales/t'
import type { GanttItem } from './ganttItemMapping'

const TABLE_COLUMN_KEYS = [
  'title',
  'status',
  'plannedStartDate',
  'plannedEndDate',
  'actualStartDate',
  'actualEndDate',
] as const

/** 表形式での進捗確認パネル（開発Todo_Web版問題集・ガント充実_v1.0 D-10）。ローカル版の
 * `ScheduleGrid`系コンポーネントは編集用の入力欄・行操作を多数持ち読取専用化に不向きなため
 * 移植せず、公開済みのガントデータ（`GanttItemIn`、公開時点のスナップショット）だけで完結する
 * 新規の読取専用テーブルとして実装する。日次ノルマ達成率・残量等の進捗値（都度算出・保存禁止
 * の対象、CLAUDE.md）は含めない（D-10の留意点どおり、公開時点で陳腐化しうる値を増やさない
 * ための判断）。 */
export function PublishGanttTable({ items }: { items: GanttItem[] }) {
  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-left text-sm">
        <thead>
          <tr className="border-b border-border-strong text-text-secondary">
            {TABLE_COLUMN_KEYS.map((key) => (
              <th key={key} className="px-2 py-1 font-medium">
                {t(`gantt.table.${key}`)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {items.map((item) => (
            <tr key={item.local_item_id} className="border-b border-border text-text-primary">
              <td className="px-2 py-1">{item.title}</td>
              <td className="px-2 py-1">{t(`gantt.status.${item.status}`)}</td>
              <td className="px-2 py-1">{item.planned_start_date}</td>
              <td className="px-2 py-1">{item.planned_end_date}</td>
              <td className="px-2 py-1">{item.actual_start_date ?? ''}</td>
              <td className="px-2 py-1">{item.actual_end_date ?? ''}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
