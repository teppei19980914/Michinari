import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import { t } from '../../locales/t'
import type {
  ScheduleRevisionProposalItemRead,
  ScheduleRevisionProposalRead,
} from '../../api/schedule'
import { ScheduleTabPanelsSection } from './ScheduleTabPanelsSection'
import type { ScheduleDraft } from './scheduleDraftTypes'
import type { buildScheduleTabLayout } from './scheduleRevisionBandMapping'
import type { useScheduleEditorState } from './useScheduleEditorState'
import type { useScheduleRevision } from './useScheduleRevision'

const noop = vi.fn()

function draft(itemCount: number): ScheduleDraft {
  return {
    revision: 1,
    columns: [],
    items: Array.from({ length: itemCount }, (_, index) => ({
      key: `id:${index + 1}`,
      id: index + 1,
      tempKey: null,
      title: `作業${index + 1}`,
      description: null,
      plannedStartDate: '2026-11-01',
      plannedEndDate: '2026-11-10',
      status: 'NOT_STARTED' as const,
      actualStartDate: null,
      actualEndDate: null,
      cells: {},
    })),
  }
}

function buildEditor(
  overrides: Partial<ReturnType<typeof useScheduleEditorState>> = {},
): ReturnType<typeof useScheduleEditorState> {
  return {
    hasUnsavedChanges: false,
    frozenRowCount: 0,
    frozenColumnCount: 1,
    today: '2026-11-23',
    fieldErrorsByItemKey: {},
    columnErrorsByKey: {},
    columnHasAnyValue: vi.fn().mockReturnValue(false),
    addRow: noop,
    moveRow: noop,
    insertRowBelow: noop,
    removeRow: noop,
    updateItem: noop,
    changeStatus: noop,
    updateCell: noop,
    renameColumn: noop,
    moveColumn: noop,
    removeColumn: noop,
    conflict: false,
    resolveConflictReload: noop,
    resolveConflictKeepEditing: noop,
    ...overrides,
  } as unknown as ReturnType<typeof useScheduleEditorState>
}

function buildRevision(
  overrides: Partial<ReturnType<typeof useScheduleRevision>> = {},
): ReturnType<typeof useScheduleRevision> {
  return { isDeciding: false, decide: noop, ...overrides } as unknown as ReturnType<
    typeof useScheduleRevision
  >
}

function buildLayout(): ReturnType<typeof buildScheduleTabLayout> {
  return {
    maxItems: 100,
    maxCustomColumns: 10,
    ganttDayWidthMinRem: 1.75,
    ganttDayWidthMaxRem: 4.5,
    maxFrozenRowCount: 0,
    maxFrozenColumnCount: 7,
    canAddRow: true,
    canAddColumn: true,
  }
}

function changeItem(
  overrides: Partial<ScheduleRevisionProposalItemRead> = {},
): ScheduleRevisionProposalItemRead {
  return {
    id: 1,
    schedule_item_id: 1,
    kind: 'CHANGE',
    before_planned_start_date: '2026-11-01',
    before_planned_end_date: '2026-11-10',
    before_status: 'NOT_STARTED',
    proposed_planned_start_date: '2026-11-15',
    proposed_planned_end_date: '2026-11-20',
    reason: '遅れているため',
    decision: 'PENDING',
    applied_planned_start_date: null,
    applied_planned_end_date: null,
    reject_reason: null,
    is_stale: false,
    ...overrides,
  }
}

function proposal(overrides: Partial<ScheduleRevisionProposalRead> = {}): ScheduleRevisionProposalRead {
  return {
    id: 100,
    goal_id: 1,
    trigger: 'AUTO',
    record_date: '2026-11-23',
    summary: null,
    status: 'PENDING',
    items: [],
    ...overrides,
  }
}

function renderSection(overrides: Partial<Parameters<typeof ScheduleTabPanelsSection>[0]> = {}) {
  return render(
    <ScheduleTabPanelsSection
      editor={buildEditor()}
      revision={buildRevision()}
      draft={draft(1)}
      readOnly={false}
      showGantt={true}
      goToTodaySignal={0}
      layout={buildLayout()}
      proposal={null}
      itemTitleById={{}}
      proposedBandByItemId={{}}
      datesFor={() => ({ start: '', end: '' })}
      setDates={noop}
      blockedReasonFor={() => null}
      holidayIsoDates={new Set()}
      holidayYearFrom={1955}
      holidayYearTo={2027}
      {...overrides}
    />,
  )
}

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('ScheduleTabPanelsSection', () => {
  it('proposalが無ければ修正案パネルを表示しない', () => {
    renderSection({ proposal: null })
    expect(screen.queryByText(t('schedule.revision.title'))).toBe(null)
  })

  it('proposalに未判断の変更行があれば修正案パネルを表示する', () => {
    renderSection({
      proposal: proposal({ items: [changeItem()] }),
      datesFor: (item) => ({
        start: item.proposed_planned_start_date ?? '',
        end: item.proposed_planned_end_date ?? '',
      }),
    })
    expect(screen.getByText(t('schedule.revision.title'))).not.toBe(null)
  })

  it('表（ScheduleTabGridArea）と版数不一致ダイアログを表示する', () => {
    renderSection()
    expect(screen.getAllByTestId('schedule-data-row')).toHaveLength(1)
  })

  it('conflict=trueのとき版数不一致ダイアログを表示する', () => {
    renderSection({ editor: buildEditor({ conflict: true }) })
    expect(screen.getByText(t('schedule.conflict.title'))).not.toBe(null)
  })
})
