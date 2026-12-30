import { useState } from 'react'
import {
  ScheduleGanttDateHeader,
  ScheduleGanttOverlay,
  type DateRangeIso,
  type DayTypeRun,
  type ScheduleGanttItemInput,
} from 'schedule-gantt-shared'
import { getLocale, t } from '../../locales/t'
import { PublishGanttRow } from './PublishGanttRow'
import { buildGanttLabelTitle } from './ganttItemMapping'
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
 * `PublishGanttPage`から複雑度対策（CODING_RULES.md「保守性」）で分離した。ガント帯側の
 * 日付見出し（`ScheduleGanttDateHeader`）の高さ（2段、h-5×2=h-10）と項目名列側の見出し
 * スペーサーの高さを揃える必要がある（利用者指摘：公開ビューアには日付が見えず期間が
 * 分かりづらい）。項目名列とガント帯は別々のflex子要素（横スクロール可否が異なるため）
 * なので、マウスオーバー中の行を両方とも強調するには`hoveredIndex`をここで持ち上げて
 * 同じ添字の行同士を同期させる必要がある（利用者指摘：マウスオーバー中の行が視覚的に
 * 分かりづらい。ローカル版`ScheduleGanttPanelRow`はラベル列とガント帯が同じ行のDOMに
 * あるためCSSの`group-hover`のみで済むが、ここでは済まない）。 */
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
  holidayIsoDates,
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
  holidayIsoDates: ReadonlySet<string>
}) {
  const [hoveredIndex, setHoveredIndex] = useState<number | null>(null)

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
          <div className="flex h-10 items-center text-xs font-medium text-text-primary">
            {t('gantt.table.title')}
          </div>
          {snapshotItems.map((item, index) => (
            <div
              key={item.local_item_id}
              title={buildGanttLabelTitle(item)}
              className={`flex h-8 items-center truncate text-sm text-text-primary ${
                hoveredIndex === index ? 'bg-surface-muted' : ''
              }`}
              onMouseEnter={() => setHoveredIndex(index)}
              onMouseLeave={() => setHoveredIndex(null)}
            >
              {item.title}
            </div>
          ))}
        </div>
        <div className="flex-1 overflow-x-auto">
          <div style={{ width: `${ganttWidthRem}rem` }}>
            <ScheduleGanttDateHeader
              rangeStartIso={range.startIso}
              rangeEndIso={range.endIso}
              dayWidthRem={dayWidthRem}
              holidayIsoDates={holidayIsoDates}
              locale={getLocale()}
            />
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
                    isHighlighted={hoveredIndex === index}
                    onMouseEnter={() => setHoveredIndex(index)}
                    onMouseLeave={() => setHoveredIndex(null)}
                  />
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </>
  )
}
