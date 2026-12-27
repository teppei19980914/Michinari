import { ScheduleGanttOverlay, type DateRangeIso, type DayTypeRun, type ScheduleGanttItemInput } from 'schedule-gantt-shared'
import { t } from '../../locales/t'
import { PublishGanttRow } from './PublishGanttRow'
import type { GanttItem } from './ganttItemMapping'

function LegendSwatch({ className, label }: { className: string; label: string }) {
  return (
    <span className="flex items-center gap-1 text-xs text-text-muted">
      <span className={`inline-block h-2 w-4 rounded ${className}`} aria-hidden="true" />
      {label}
    </span>
  )
}

/** 凡例＋項目名カラム（固定）＋ガント帯（横スクロール）の2カラムレイアウト（単位3）。
 * `PublishGanttPage`から複雑度対策（CODING_RULES.md「保守性」）で分離した。 */
export function PublishGanttChart({
  snapshotItems,
  items,
  range,
  dayWidthRem,
  ganttWidthRem,
  dayTypeRuns,
  todayLineLeftRem,
  today,
  labelColumnWidthRem,
}: {
  snapshotItems: GanttItem[]
  items: ScheduleGanttItemInput[]
  range: DateRangeIso
  dayWidthRem: number
  ganttWidthRem: number
  dayTypeRuns: DayTypeRun[]
  todayLineLeftRem: number
  today: string
  labelColumnWidthRem: number
}) {
  return (
    <>
      <div className="flex flex-wrap gap-3">
        <LegendSwatch className="bg-schedule-planned-bg" label={t('gantt.legendPlanned')} />
        <LegendSwatch className="bg-accent" label={t('gantt.legendActual')} />
        <LegendSwatch className="bg-schedule-saturday-bg" label={t('gantt.legendSaturday')} />
        <LegendSwatch className="bg-schedule-holiday-bg" label={t('gantt.legendHoliday')} />
        <LegendSwatch className="bg-schedule-today-line" label={t('gantt.todayLabel')} />
        <LegendSwatch className="bg-schedule-delay-mark" label={t('gantt.legendDelay')} />
      </div>
      <div className="flex">
        <div style={{ width: `${labelColumnWidthRem}rem` }} className="flex shrink-0 flex-col">
          {snapshotItems.map((item) => (
            <div
              key={item.local_item_id}
              title={item.title}
              className="flex h-8 items-center truncate text-sm text-text-primary"
            >
              {item.title}
            </div>
          ))}
        </div>
        <div className="flex-1 overflow-x-auto">
          <div className="relative" style={{ width: `${ganttWidthRem}rem` }}>
            <ScheduleGanttOverlay dayTypeRuns={dayTypeRuns} todayLineLeftRem={todayLineLeftRem} />
            <div className="flex flex-col">
              {items.map((item, index) => (
                <PublishGanttRow
                  key={snapshotItems[index].local_item_id}
                  item={item}
                  rangeStartIso={range.startIso}
                  dayWidthRem={dayWidthRem}
                  today={today}
                />
              ))}
            </div>
          </div>
        </div>
      </div>
    </>
  )
}
