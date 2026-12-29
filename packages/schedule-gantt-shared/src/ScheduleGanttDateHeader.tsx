import { addDays, format, getDate, getMonth, getYear, parseISO } from 'date-fns'
import { daysBetween } from './dateRange'
import { classifyDayType } from './scheduleGanttGeometry'

export type ScheduleGanttLocale = 'ja' | 'en'

type MonthHeaderCell = { key: string; label: string; leftRem: number; widthRem: number }

function monthLabel(date: Date, locale: ScheduleGanttLocale): string {
  return locale === 'en' ? format(date, 'MMM yyyy') : format(date, 'yyyy年M月')
}

function buildMonthCells(
  rangeStartIso: string,
  totalDays: number,
  dayWidthRem: number,
  locale: ScheduleGanttLocale,
): MonthHeaderCell[] {
  const cells: MonthHeaderCell[] = []
  let groupStartOffset = 0
  let groupYearMonth = ''

  for (let offset = 0; offset < totalDays; offset += 1) {
    const date = addDays(parseISO(rangeStartIso), offset)
    const yearMonth = `${getYear(date)}-${getMonth(date)}`
    if (offset === 0) {
      groupYearMonth = yearMonth
      continue
    }
    if (yearMonth !== groupYearMonth) {
      cells.push({
        key: `${groupYearMonth}-${groupStartOffset}`,
        label: monthLabel(addDays(parseISO(rangeStartIso), groupStartOffset), locale),
        leftRem: groupStartOffset * dayWidthRem,
        widthRem: (offset - groupStartOffset) * dayWidthRem,
      })
      groupStartOffset = offset
      groupYearMonth = yearMonth
    }
  }
  cells.push({
    key: `${groupYearMonth}-${groupStartOffset}`,
    label: monthLabel(addDays(parseISO(rangeStartIso), groupStartOffset), locale),
    leftRem: groupStartOffset * dayWidthRem,
    widthRem: (totalDays - groupStartOffset) * dayWidthRem,
  })
  return cells
}

function dayHeaderBgClassName(date: Date, holidayIsoDates: ReadonlySet<string>): string {
  const iso = format(date, 'yyyy-MM-dd')
  const dayType = classifyDayType(iso, holidayIsoDates)
  if (dayType === 'holiday') {
    return 'bg-schedule-holiday-bg'
  }
  if (dayType === 'saturday') {
    return 'bg-schedule-saturday-bg'
  }
  return ''
}

/**
 * ガントの日付見出し（年月の段と日の段の2段、frontend/`ScheduleGanttHeader.tsx`から
 * 単位3で共有化。`publish_viewer`はD-06閲覧専用のためこれまで日付見出しを持たず、
 * 本日線・土日祝の網掛けだけでは期間が分かりづらいという利用者指摘を受けて追加した）。
 * 収録範囲外の年の注記（D-45）は各アプリの翻訳文言に依存するため、ここには含めない
 * （呼び出し側が必要なら別途表示する）。
 */
export function ScheduleGanttDateHeader({
  rangeStartIso,
  rangeEndIso,
  dayWidthRem,
  holidayIsoDates,
  locale,
}: {
  rangeStartIso: string
  rangeEndIso: string
  dayWidthRem: number
  holidayIsoDates: ReadonlySet<string>
  locale: ScheduleGanttLocale
}) {
  const totalDays = daysBetween(rangeStartIso, rangeEndIso) + 1
  const monthCells = buildMonthCells(rangeStartIso, totalDays, dayWidthRem, locale)

  return (
    <div>
      <div className="relative h-5" style={{ width: `${totalDays * dayWidthRem}rem` }}>
        {monthCells.map((cell) => (
          <div
            key={cell.key}
            className="absolute truncate border-l border-border text-xs text-text-secondary"
            style={{ left: `${cell.leftRem}rem`, width: `${cell.widthRem}rem` }}
          >
            {cell.label}
          </div>
        ))}
      </div>
      <div className="relative h-5" style={{ width: `${totalDays * dayWidthRem}rem` }}>
        {Array.from({ length: totalDays }, (_, offset) => {
          const date = addDays(parseISO(rangeStartIso), offset)
          return (
            <div
              key={offset}
              className={`absolute border-l border-border text-center text-xs text-text-faint ${dayHeaderBgClassName(date, holidayIsoDates)}`}
              style={{ left: `${offset * dayWidthRem}rem`, width: `${dayWidthRem}rem` }}
            >
              {getDate(date)}
            </div>
          )
        })}
      </div>
    </div>
  )
}
