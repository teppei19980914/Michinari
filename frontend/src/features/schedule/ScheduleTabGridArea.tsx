import { ScheduleEmptyState } from './ScheduleEmptyState'
import { ScheduleGanttPanel } from './ScheduleGanttPanel'
import { ScheduleGrid, type ScheduleGridProps } from './ScheduleGrid'
import type { ScheduleDraft } from './scheduleDraftTypes'

type ScheduleTabGridAreaProps = Omit<ScheduleGridProps, 'draft'> & {
  draft: ScheduleDraft
  showGantt: boolean
  today: string
  ganttDayWidthMinRem: number
  ganttDayWidthMaxRem: number
  holidayIsoDates: ReadonlySet<string>
  holidayYearFrom: number | null
  holidayYearTo: number | null
  goToTodaySignal: number
  proposedBandByItemId: Record<number, { start: string; end: string }>
  onAddRow: () => void
}

/**
 * `ScheduleTab`の本体（行が0件なら空の案内、それ以外はガントパネル＋表）。`ScheduleTab`を
 * 1関数100行以内に収めるための分離（CODING_RULES.md「保守性（複雑度）」）。
 */
export function ScheduleTabGridArea({
  draft,
  showGantt,
  today,
  ganttDayWidthMinRem,
  ganttDayWidthMaxRem,
  holidayIsoDates,
  holidayYearFrom,
  holidayYearTo,
  goToTodaySignal,
  proposedBandByItemId,
  onAddRow,
  ...gridProps
}: ScheduleTabGridAreaProps) {
  if (draft.items.length === 0) {
    return <ScheduleEmptyState readOnly={gridProps.readOnly} onAddRow={onAddRow} />
  }

  return (
    <>
      {showGantt && (
        <ScheduleGanttPanel
          items={draft.items}
          frozenRowCount={gridProps.frozenRowCount}
          today={today}
          ganttDayWidthMinRem={ganttDayWidthMinRem}
          ganttDayWidthMaxRem={ganttDayWidthMaxRem}
          holidayIsoDates={holidayIsoDates}
          holidayYearFrom={holidayYearFrom}
          holidayYearTo={holidayYearTo}
          goToTodaySignal={goToTodaySignal}
          proposedBandByItemId={proposedBandByItemId}
        />
      )}
      <ScheduleGrid draft={draft} {...gridProps} />
    </>
  )
}
