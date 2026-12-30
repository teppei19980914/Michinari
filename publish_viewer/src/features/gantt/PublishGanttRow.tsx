import {
  computeActualBandRange,
  computeBandRem,
  computeDelayInfo,
  computeDelayMarkLeftRem,
  type ScheduleGanttItemInput,
} from 'schedule-gantt-shared'
import { t } from '../../locales/t'

/** 実績帯の色（元のScheduleGanttRow.tsxと同じ対応、D-18）。未着手は実績帯を持たないため
 * 使われない（`computeActualBandRange`が常にnullを返す）。 */
const ACTUAL_BAND_COLOR_CLASS: Record<ScheduleGanttItemInput['status'], string> = {
  NOT_STARTED: '',
  IN_PROGRESS: 'bg-accent',
  DONE: 'bg-success',
  CANCELLED: 'bg-border-strong',
}

/** 遅れの印のtitle属性文言（開発Todo_Web版問題集・ガント充実_v1.0 D-11）。ローカル版の
 * `ScheduleGanttRow.tsx`が使うTooltipコンポーネントは公開ビューアに無いため、ブラウザ標準の
 * title属性で簡易に表示する（D-06閲覧専用の範囲内、クリック操作等は追加しない）。呼び出し元
 * （`delayInfo !== null`の分岐内）でnullでないことを保証済みのため、ここではガードしない。 */
function delayTitle(delayInfo: NonNullable<ReturnType<typeof computeDelayInfo>>): string {
  const key = delayInfo.kind === 'START_DELAY' ? 'gantt.notStartedDelayDays' : 'gantt.delayDays'
  return t(key, { days: delayInfo.days })
}

/** 1行分のガント帯（予定・実績・遅れの印）を表示する（単位3、D-11で遅れの印を追加）。
 * 計算は既存ロジック（schedule-gantt-shared）を再利用。`isHighlighted`は呼び出し元
 * （`PublishGanttChart`）がラベル列とこの行のどちらをマウスオーバーしても両方を同期して
 * 強調するために持つ状態（利用者指摘：マウスオーバー中の行が視覚的に分かりづらい。ラベル列と
 * ガント帯が別々のDOM階層にあるため、CSSのみの`group-hover`では両方を揃えられない）。 */
export function PublishGanttRow({
  item,
  rangeStartIso,
  dayWidthRem,
  today,
  isHighlighted,
  onMouseEnter,
  onMouseLeave,
}: {
  item: ScheduleGanttItemInput
  rangeStartIso: string
  dayWidthRem: number
  today: string
  isHighlighted: boolean
  onMouseEnter: () => void
  onMouseLeave: () => void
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
  const delayInfo = computeDelayInfo(item, today)
  const delayMarkLeftRem = computeDelayMarkLeftRem(plannedBand, actualBand)

  return (
    <div
      className={`relative h-8 w-full ${isHighlighted ? 'bg-surface-muted' : ''}`}
      onMouseEnter={onMouseEnter}
      onMouseLeave={onMouseLeave}
    >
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
      {delayInfo !== null && (
        <div
          data-testid="delay-mark"
          title={delayTitle(delayInfo)}
          className="absolute top-0 h-full w-0.5 bg-schedule-delay-mark"
          style={{ left: `${delayMarkLeftRem}rem` }}
        />
      )}
    </div>
  )
}
