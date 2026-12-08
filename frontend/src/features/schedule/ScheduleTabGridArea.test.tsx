import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import { t } from '../../locales/t'
import { ScheduleTabGridArea } from './ScheduleTabGridArea'
import type { ScheduleDraft } from './scheduleDraftTypes'

const onAddRow = vi.fn()
const onMoveRow = vi.fn()
const onInsertRowBelow = vi.fn()
const onRemoveRow = vi.fn()
const onFieldChange = vi.fn()
const onStatusChange = vi.fn()
const onCellChange = vi.fn()
const onRenameColumn = vi.fn()
const onMoveColumn = vi.fn()
const onRemoveColumn = vi.fn()
const columnHasAnyValue = vi.fn().mockReturnValue(false)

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

function renderArea(overrides: Partial<Parameters<typeof ScheduleTabGridArea>[0]> = {}) {
  return render(
    <ScheduleTabGridArea
      draft={draft(1)}
      readOnly={false}
      showGantt={true}
      frozenRowCount={0}
      frozenColumnCount={1}
      today="2026-11-05"
      ganttDayWidthMinRem={1.75}
      ganttDayWidthMaxRem={4.5}
      holidayIsoDates={new Set()}
      holidayYearFrom={1955}
      holidayYearTo={2027}
      goToTodaySignal={0}
      proposedBandByItemId={{}}
      fieldErrorsByItemKey={{}}
      columnErrorsByKey={{}}
      columnHasAnyValue={columnHasAnyValue}
      onAddRow={onAddRow}
      onMoveRow={onMoveRow}
      onInsertRowBelow={onInsertRowBelow}
      onRemoveRow={onRemoveRow}
      onFieldChange={onFieldChange}
      onStatusChange={onStatusChange}
      onCellChange={onCellChange}
      onRenameColumn={onRenameColumn}
      onMoveColumn={onMoveColumn}
      onRemoveColumn={onRemoveColumn}
      {...overrides}
    />,
  )
}

beforeEach(() => {
  vi.clearAllMocks()
})

afterEach(() => {
  cleanup()
})

describe('ScheduleTabGridArea', () => {
  it('行が0件のときは空の案内を表示する', () => {
    renderArea({ draft: draft(0) })
    expect(screen.getByText(t('schedule.empty.title'))).not.toBe(null)
  })

  it('showGantt=trueならガントパネルと表の両方を表示する', () => {
    renderArea({ showGantt: true })
    expect(screen.getByTestId('schedule-gantt-panel-row')).not.toBe(null)
    expect(screen.getByTestId('schedule-data-row')).not.toBe(null)
  })

  it('showGantt=falseなら表のみ表示する', () => {
    renderArea({ showGantt: false })
    expect(screen.queryByTestId('schedule-gantt-panel-row')).toBe(null)
    expect(screen.getByTestId('schedule-data-row')).not.toBe(null)
  })
})
