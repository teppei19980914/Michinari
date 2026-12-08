import { useMemo, useRef } from 'react'
import { ScheduleGanttPanelHeaderRow } from './ScheduleGanttPanelHeaderRow'
import { ScheduleGanttPanelRow } from './ScheduleGanttPanelRow'
import { ScheduleOverlaidRows } from './ScheduleOverlaidRows'
import { GANTT_LABEL_WIDTH_REM } from './scheduleColumnLayout'
import { ganttRelevantSignature, toGanttItems } from './scheduleGanttItemAdapter'
import type { ScheduleDraftItem } from './scheduleDraftTypes'
import { useScheduleGridGeometry } from './useScheduleGridGeometry'
import { useScrollToToday } from './useScrollToToday'
import { useViewportWidthRem } from './useViewportWidthRem'

export type ScheduleGanttPanelProps = {
  items: ScheduleDraftItem[]
  frozenRowCount: number
  today: string
  ganttDayWidthMinRem: number
  ganttDayWidthMaxRem: number
  holidayIsoDates: ReadonlySet<string>
  holidayYearFrom: number | null
  holidayYearTo: number | null
  goToTodaySignal: number
  proposedBandByItemId: Record<number, { start: string; end: string }>
}

function proposedBandFor(
  item: ScheduleDraftItem,
  proposedBandByItemId: Record<number, { start: string; end: string }>,
): { start: string; end: string } | null {
  return item.id !== null ? proposedBandByItemId[item.id] ?? null : null
}

/**
 * ガントチャートパネル（D-02改訂：表`ScheduleGrid`とは別パネルに分離、チェックボックスで
 * 表示・非表示を切り替え）。行の高さは表側と同期しない（利用者確認済み、それぞれ独立した
 * 一覧でよい）ため、表側のスクロール位置や行の並びとは無関係に自前でスクロール・座標を
 * 持つ。座標の算出は表側と同じ`useScheduleGridGeometry`を使うが、固定エリアの幅は
 * ラベル列1列分（`GANTT_LABEL_WIDTH_REM`）のみ（行操作列・追加列は表側にしかない）。
 */
export function ScheduleGanttPanel({
  items,
  frozenRowCount,
  today,
  ganttDayWidthMinRem,
  ganttDayWidthMaxRem,
  holidayIsoDates,
  holidayYearFrom,
  holidayYearTo,
  goToTodaySignal,
  proposedBandByItemId,
}: ScheduleGanttPanelProps) {
  const scrollRef = useRef<HTMLDivElement>(null)
  const viewportWidthRem = useViewportWidthRem()

  const ganttRelevantKey = ganttRelevantSignature(items)
  // eslint-disable-next-line react-hooks/exhaustive-deps -- ganttRelevantKeyが実質的な依存値
  const ganttItems = useMemo(() => toGanttItems(items), [ganttRelevantKey])
  const { range, dayWidthRem, ganttWidthRem, dayTypeRuns, todayLineLeftRem } =
    useScheduleGridGeometry(
      ganttItems,
      today,
      ganttDayWidthMinRem,
      ganttDayWidthMaxRem,
      holidayIsoDates,
      viewportWidthRem,
      GANTT_LABEL_WIDTH_REM,
    )
  useScrollToToday(
    scrollRef,
    goToTodaySignal,
    viewportWidthRem,
    GANTT_LABEL_WIDTH_REM,
    ganttWidthRem,
    todayLineLeftRem,
  )

  const frozenItems = items.slice(0, frozenRowCount)
  const scrollableItems = items.slice(frozenRowCount)

  const renderRow = (item: ScheduleDraftItem) => (
    <ScheduleGanttPanelRow
      key={item.key}
      item={item}
      rangeStartIso={range.startIso}
      dayWidthRem={dayWidthRem}
      ganttWidthRem={ganttWidthRem}
      today={today}
      proposedBand={proposedBandFor(item, proposedBandByItemId)}
    />
  )

  return (
    <div ref={scrollRef} className="overflow-x-auto" data-testid="schedule-gantt-panel-scroll">
      <div className="sticky top-0 z-20 bg-surface">
        <ScheduleGanttPanelHeaderRow
          range={range}
          dayWidthRem={dayWidthRem}
          holidayIsoDates={holidayIsoDates}
          holidayYearFrom={holidayYearFrom}
          holidayYearTo={holidayYearTo}
        />
        <ScheduleOverlaidRows
          fixedAreaWidthRem={GANTT_LABEL_WIDTH_REM}
          dayTypeRuns={dayTypeRuns}
          todayLineLeftRem={todayLineLeftRem}
        >
          {frozenItems.map(renderRow)}
        </ScheduleOverlaidRows>
      </div>

      <ScheduleOverlaidRows
        fixedAreaWidthRem={GANTT_LABEL_WIDTH_REM}
        dayTypeRuns={dayTypeRuns}
        todayLineLeftRem={todayLineLeftRem}
      >
        {scrollableItems.map(renderRow)}
      </ScheduleOverlaidRows>
    </div>
  )
}
