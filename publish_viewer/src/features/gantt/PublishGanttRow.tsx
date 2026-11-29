import { computeActualBandRange, computeBandRem, type ScheduleGanttItemInput } from 'schedule-gantt-shared'

/** 実績帯の色（元のScheduleGanttRow.tsxと同じ対応、D-18）。未着手は実績帯を持たないため
 * 使われない（`computeActualBandRange`が常にnullを返す）。 */
const ACTUAL_BAND_COLOR_CLASS: Record<ScheduleGanttItemInput['status'], string> = {
  NOT_STARTED: '',
  IN_PROGRESS: 'bg-accent',
  DONE: 'bg-success',
  CANCELLED: 'bg-border-strong',
}

/** 1行分のガント帯（予定・実績）のみを表示する簡易版（単位3、D-06 閲覧専用のため
 * ツールチップ・遅れの印は持たない。計算は既存ロジック（schedule-gantt-shared）を再利用）。 */
export function PublishGanttRow({
  item,
  rangeStartIso,
  dayWidthRem,
  today,
}: {
  item: ScheduleGanttItemInput
  rangeStartIso: string
  dayWidthRem: number
  today: string
}) {
  const plannedBand = computeBandRem(
    rangeStartIso,
    item.planned_start_date,
    item.planned_end_date,
    dayWidthRem,
  )
  const actualRange = computeActualBandRange(item, today)
  const actualBand = actualRange
    ? computeBandRem(rangeStartIso, actualRange.startIso, actualRange.endIso, dayWidthRem)
    : null

  return (
    <div className="relative h-8 w-full">
      <div
        data-testid="planned-band"
        className="absolute top-1 h-2 rounded bg-schedule-planned-bg"
        style={{ left: `${plannedBand.leftRem}rem`, width: `${plannedBand.widthRem}rem` }}
      />
      {actualBand && (
        <div
          data-testid="actual-band"
          className={`absolute top-4 h-2 rounded ${ACTUAL_BAND_COLOR_CLASS[item.status]}`}
          style={{ left: `${actualBand.leftRem}rem`, width: `${actualBand.widthRem}rem` }}
        />
      )}
    </div>
  )
}
