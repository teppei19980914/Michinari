import type {
  ScheduleRevisionProposalItemRead,
  ScheduleRevisionProposalRead,
} from '../../api/schedule'
import { ScheduleConflictDialog } from './ScheduleConflictDialog'
import { ScheduleRevisionPanel } from './ScheduleRevisionPanel'
import { ScheduleTabGridArea } from './ScheduleTabGridArea'
import type { ScheduleDraft } from './scheduleDraftTypes'
import { buildFieldChangeHandler } from './scheduleFieldChangeHandler'
import type { buildScheduleTabLayout } from './scheduleRevisionBandMapping'
import type { useScheduleEditorState } from './useScheduleEditorState'
import type { EditedDates } from './useScheduleRevisionEditedDates'
import type { useScheduleRevision } from './useScheduleRevision'

/** 修正案パネル・表（ガントパネル含む）・版数不一致ダイアログをまとめる。`ScheduleTab`を
 * 1関数100行以内に収めるための分離（CODING_RULES.md「保守性（複雑度）」）。 */
export function ScheduleTabPanelsSection({
  editor,
  revision,
  draft,
  readOnly,
  showGantt,
  goToTodaySignal,
  layout,
  proposal,
  itemTitleById,
  proposedBandByItemId,
  datesFor,
  setDates,
  blockedReasonFor,
  holidayIsoDates,
  holidayYearFrom,
  holidayYearTo,
}: {
  editor: ReturnType<typeof useScheduleEditorState>
  revision: ReturnType<typeof useScheduleRevision>
  draft: ScheduleDraft
  readOnly: boolean
  showGantt: boolean
  goToTodaySignal: number
  layout: ReturnType<typeof buildScheduleTabLayout>
  proposal: ScheduleRevisionProposalRead | null
  itemTitleById: Record<number, string>
  proposedBandByItemId: Record<number, EditedDates>
  datesFor: (item: ScheduleRevisionProposalItemRead) => EditedDates
  setDates: (itemId: number, dates: EditedDates) => void
  blockedReasonFor: (itemId: number) => string | null
  holidayIsoDates: ReadonlySet<string>
  holidayYearFrom: number | null
  holidayYearTo: number | null
}) {
  return (
    <>
      {proposal && (
        <ScheduleRevisionPanel
          proposal={proposal}
          itemTitleById={itemTitleById}
          canDecide={!editor.hasUnsavedChanges}
          isDeciding={revision.isDeciding}
          readOnly={readOnly}
          datesFor={datesFor}
          setDates={setDates}
          onDecide={(decisions) => revision.decide(proposal.id, decisions)}
          blockedReasonFor={blockedReasonFor}
        />
      )}

      <ScheduleTabGridArea
        draft={draft}
        readOnly={readOnly}
        showGantt={showGantt}
        frozenRowCount={editor.frozenRowCount}
        frozenColumnCount={editor.frozenColumnCount}
        today={editor.today as string}
        ganttDayWidthMinRem={layout.ganttDayWidthMinRem}
        ganttDayWidthMaxRem={layout.ganttDayWidthMaxRem}
        holidayIsoDates={holidayIsoDates}
        holidayYearFrom={holidayYearFrom}
        holidayYearTo={holidayYearTo}
        goToTodaySignal={goToTodaySignal}
        proposedBandByItemId={proposedBandByItemId}
        fieldErrorsByItemKey={editor.fieldErrorsByItemKey}
        columnErrorsByKey={editor.columnErrorsByKey}
        columnHasAnyValue={editor.columnHasAnyValue}
        onAddRow={editor.addRow}
        onMoveRow={editor.moveRow}
        onInsertRowBelow={editor.insertRowBelow}
        onRemoveRow={editor.removeRow}
        onFieldChange={buildFieldChangeHandler(editor)}
        onStatusChange={editor.changeStatus}
        onCellChange={editor.updateCell}
        onRenameColumn={editor.renameColumn}
        onMoveColumn={editor.moveColumn}
        onRemoveColumn={editor.removeColumn}
      />

      <ScheduleConflictDialog
        open={editor.conflict}
        onReload={editor.resolveConflictReload}
        onKeepEditing={editor.resolveConflictKeepEditing}
      />
    </>
  )
}
