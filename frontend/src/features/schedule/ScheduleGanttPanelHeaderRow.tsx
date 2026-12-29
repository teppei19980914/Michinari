import { t } from '../../locales/t'
import { ScheduleGanttHeader } from './ScheduleGanttHeader'
import { stickyStyle } from './scheduleColumnLayout'
import type { DateRangeIso } from './scheduleGanttGeometry'

/** `ScheduleGanttPanel`のヘッダ行（作業項目名ラベルの見出し＋日付見出し）。 */
export function ScheduleGanttPanelHeaderRow({
  range,
  dayWidthRem,
  holidayIsoDates,
  holidayYearFrom,
  holidayYearTo,
  labelColumnWidthRem,
}: {
  range: DateRangeIso
  dayWidthRem: number
  holidayIsoDates: ReadonlySet<string>
  holidayYearFrom: number | null
  holidayYearTo: number | null
  labelColumnWidthRem: number
}) {
  return (
    <div className="flex items-stretch border-b border-border-strong bg-surface-muted">
      <div
        className="shrink-0 bg-surface-muted p-1 text-xs font-medium text-text-primary"
        style={{ width: `${labelColumnWidthRem}rem`, ...stickyStyle(0, 2) }}
      >
        {t('schedule.columns.title')}
      </div>
      <ScheduleGanttHeader
        rangeStartIso={range.startIso}
        rangeEndIso={range.endIso}
        dayWidthRem={dayWidthRem}
        holidayIsoDates={holidayIsoDates}
        holidayYearFrom={holidayYearFrom}
        holidayYearTo={holidayYearTo}
      />
    </div>
  )
}
