import { useMemo } from 'react'
import {
  computeDayTypeRuns,
  computeDayWidthRem,
  computeDisplayRange,
  computeTodayLineLeftRem,
  countDaysInclusive,
  type ScheduleGanttItemInput,
} from './scheduleGanttGeometry'

/** ガントの座標一式をまとめて計算する（複雑度対策で分離）。`fixedAreaWidthRem`は
 * スクロールしない固定エリアの実際の幅（`ScheduleGanttPanel`ではラベル列1列分の
 * `GANTT_LABEL_WIDTH_REM`、`publish_viewer`では同等の固定エリア幅）を呼び出し側が渡す。
 *
 * 行数×表示日数の計算を伴うため、`useMemo`で依存値が変わらない限り再計算しない
 * （パフォーマンスレビュー指摘。作業項目名等、座標に無関係な入力のたびに走らせない）。
 * `items`は呼び出し側（`ScheduleGrid`）が座標に関係する値だけを見て参照を安定化させている
 * 前提で、ここでは参照同一性だけを見る。 */
export function useScheduleGridGeometry(
  items: ScheduleGanttItemInput[],
  today: string,
  ganttDayWidthMinRem: number,
  ganttDayWidthMaxRem: number,
  holidayIsoDates: ReadonlySet<string>,
  viewportWidthRem: number,
  fixedAreaWidthRem: number,
) {
  return useMemo(() => {
    const range = computeDisplayRange(items, today)
    const totalDays = countDaysInclusive(range)
    const availableWidthRem = Math.max(0, viewportWidthRem - fixedAreaWidthRem)
    const dayWidthRem = computeDayWidthRem(
      totalDays,
      availableWidthRem,
      ganttDayWidthMinRem,
      ganttDayWidthMaxRem,
    )
    const ganttWidthRem = totalDays * dayWidthRem
    const dayTypeRuns = computeDayTypeRuns(
      range.startIso,
      range.endIso,
      holidayIsoDates,
      dayWidthRem,
    )
    const todayLineLeftRem = computeTodayLineLeftRem(range.startIso, today, dayWidthRem)

    return { range, dayWidthRem, ganttWidthRem, dayTypeRuns, todayLineLeftRem }
  }, [
    items,
    today,
    ganttDayWidthMinRem,
    ganttDayWidthMaxRem,
    holidayIsoDates,
    viewportWidthRem,
    fixedAreaWidthRem,
  ])
}
