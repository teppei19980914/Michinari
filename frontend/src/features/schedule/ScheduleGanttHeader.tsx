import { getYear, parseISO } from 'date-fns'
import { ScheduleGanttDateHeader } from 'schedule-gantt-shared'
import { getLocale, t } from '../../locales/t'

function buildUncoveredYears(
  rangeStartIso: string,
  rangeEndIso: string,
  holidayYearFrom: number | null,
  holidayYearTo: number | null,
): number[] {
  const startYear = getYear(parseISO(rangeStartIso))
  const endYear = getYear(parseISO(rangeEndIso))
  const years: number[] = []
  for (let year = startYear; year <= endYear; year += 1) {
    if (holidayYearFrom === null || holidayYearTo === null || year < holidayYearFrom || year > holidayYearTo) {
      years.push(year)
    }
  }
  return years
}

/**
 * ガントの日付見出し（D-21：年月の段と日の段の2段、`schedule-gantt-shared`の
 * `ScheduleGanttDateHeader`を再利用、単位3）と、収録範囲外の年の注記（D-45）。
 * 注記はアプリごとの翻訳文言に依存するため共有パッケージ側には含めず、ここで表示する。
 */
export function ScheduleGanttHeader({
  rangeStartIso,
  rangeEndIso,
  dayWidthRem,
  holidayIsoDates,
  holidayYearFrom,
  holidayYearTo,
}: {
  rangeStartIso: string
  rangeEndIso: string
  dayWidthRem: number
  holidayIsoDates: ReadonlySet<string>
  holidayYearFrom: number | null
  holidayYearTo: number | null
}) {
  const uncoveredYears = buildUncoveredYears(rangeStartIso, rangeEndIso, holidayYearFrom, holidayYearTo)

  return (
    <div>
      {uncoveredYears.map((year) => (
        <p key={year} className="text-xs text-warning-text-subtle">
          {t('schedule.gantt.uncoveredYearNotice', { year })}
        </p>
      ))}
      <ScheduleGanttDateHeader
        rangeStartIso={rangeStartIso}
        rangeEndIso={rangeEndIso}
        dayWidthRem={dayWidthRem}
        holidayIsoDates={holidayIsoDates}
        locale={getLocale()}
      />
    </div>
  )
}
