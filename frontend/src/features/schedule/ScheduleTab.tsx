import { apiErrorMessage } from '../../api/client'
import { t } from '../../locales/t'
import { useUnsavedChangesWarning } from '../record/useUnsavedChangesWarning'
import { ScheduleTabPanelsSection } from './ScheduleTabPanelsSection'
import { ScheduleTabToolbarSection } from './ScheduleTabToolbarSection'
import {
  buildItemTitleById,
  buildProposedBandByItemId,
  buildScheduleTabLayout,
} from './scheduleRevisionBandMapping'
import { useScheduleCsvImport } from './useScheduleCsvImport'
import { useScheduleEditorState } from './useScheduleEditorState'
import { useScheduleGanttDisplayState } from './useScheduleGanttDisplayState'
import { useScheduleHolidays } from './useScheduleHolidays'
import { useScheduleRevision } from './useScheduleRevision'
import { useScheduleRevisionDecisionAids } from './useScheduleRevisionDecisionAids'
import { useScheduleSaveClick } from './useScheduleSaveClick'
import { useScheduleTabErrorToasts } from './useScheduleTabErrorToasts'

/** スケジュールタブのエントリ（D-01・3.1）。`goalId`のみを受け取り自前で取得する
 * （`GanttTab.tsx`と同型）。幅の拡張（D-31）は`GoalDetailPage`側で`activeTab`を見て行う。 */
export function ScheduleTab({ goalId, readOnly }: { goalId: number; readOnly: boolean }) {
  const editor = useScheduleEditorState(goalId, readOnly)
  const { showGantt, goToTodaySignal, onToggleShowGantt, onGoToToday } = useScheduleGanttDisplayState()
  const csvImport = useScheduleCsvImport(editor)
  const revision = useScheduleRevision(goalId)
  const { datesFor, setDates, blockedReasonFor } = useScheduleRevisionDecisionAids(revision.decideOutcomes)

  const { holidayIsoDates, holidayYearFrom, holidayYearTo } = useScheduleHolidays(
    editor.draft?.items ?? [],
    editor.today,
    editor.draft !== null,
  )

  useUnsavedChangesWarning(editor.hasUnsavedChanges)
  const handleSaveClick = useScheduleSaveClick(editor)
  useScheduleTabErrorToasts(editor, revision)

  if (editor.isLoading) {
    return <p className="text-sm text-text-faint">{t('common.loading')}</p>
  }
  if (editor.isError || !editor.draft || editor.today === null) {
    return <p className="text-sm text-danger-text">{apiErrorMessage(editor.error)}</p>
  }

  // 上のガード（!editor.draft）が通った時点で、同じGET応答から来るmax_items等の値も必ず
  // 非nullになる（useScheduleEditorState.ts、draftとmax_items等は同時に設定される）。
  const draft = editor.draft
  const layout = buildScheduleTabLayout(editor, draft)
  const proposal = editor.pendingRevisionProposal
  const itemTitleById = buildItemTitleById(draft.items)
  const proposedBandByItemId = buildProposedBandByItemId(proposal, datesFor)

  return (
    <div className="flex flex-col gap-3">
      <p className="text-sm text-text-muted">{t('schedule.intro')}</p>
      <ScheduleTabToolbarSection
        readOnly={readOnly}
        frozenRowCount={editor.frozenRowCount}
        frozenColumnCount={editor.frozenColumnCount}
        maxFrozenRowCount={layout.maxFrozenRowCount}
        maxFrozenColumnCount={layout.maxFrozenColumnCount}
        canAddRow={layout.canAddRow}
        canAddColumn={layout.canAddColumn}
        hasUnsavedChanges={editor.hasUnsavedChanges}
        isSaving={editor.isSaving}
        maxItems={layout.maxItems}
        maxCustomColumns={layout.maxCustomColumns}
        isRequestingRevision={revision.isRequesting}
        showGantt={showGantt}
        onChangeFrozenRowCount={(count) => editor.updateFrozenCounts(count, editor.frozenColumnCount)}
        onChangeFrozenColumnCount={(count) => editor.updateFrozenCounts(editor.frozenRowCount, count)}
        onToggleShowGantt={onToggleShowGantt}
        onGoToToday={onGoToToday}
        onAddRow={editor.addRow}
        onAddColumn={editor.addColumn}
        onDiscard={editor.discard}
        onSave={handleSaveClick}
        onRequestRevision={revision.requestRevision}
        csvImport={csvImport}
        editor={editor}
        draft={draft}
        columnHasAnyValue={editor.columnHasAnyValue}
      />

      <ScheduleTabPanelsSection
        editor={editor}
        revision={revision}
        draft={draft}
        readOnly={readOnly}
        showGantt={showGantt}
        goToTodaySignal={goToTodaySignal}
        layout={layout}
        proposal={proposal}
        itemTitleById={itemTitleById}
        proposedBandByItemId={proposedBandByItemId}
        datesFor={datesFor}
        setDates={setDates}
        blockedReasonFor={blockedReasonFor}
        holidayIsoDates={holidayIsoDates}
        holidayYearFrom={holidayYearFrom}
        holidayYearTo={holidayYearTo}
      />
    </div>
  )
}
