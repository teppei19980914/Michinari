import { afterEach, describe, expect, it } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import { t } from '../../locales/t'
import { ScheduleGanttPanel } from './ScheduleGanttPanel'
import type { ScheduleDraftItem } from './scheduleDraftTypes'

function buildItems(count: number): ScheduleDraftItem[] {
  return Array.from({ length: count }, (_, index) => ({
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
  }))
}

function renderPanel(overrides: Partial<Parameters<typeof ScheduleGanttPanel>[0]> = {}) {
  return render(
    <ScheduleGanttPanel
      items={buildItems(3)}
      frozenRowCount={1}
      today="2026-11-05"
      ganttDayWidthMinRem={1.75}
      ganttDayWidthMaxRem={4.5}
      holidayIsoDates={new Set()}
      holidayYearFrom={1955}
      holidayYearTo={2027}
      goToTodaySignal={0}
      proposedBandByItemId={{}}
      {...overrides}
    />,
  )
}

afterEach(() => {
  cleanup()
})

describe('ScheduleGanttPanel', () => {
  it('全行分のガント行とラベルを表示する', () => {
    renderPanel()
    expect(screen.getAllByTestId('schedule-gantt-panel-row')).toHaveLength(3)
    expect(screen.getByText('作業1')).not.toBe(null)
    expect(screen.getByText('作業3')).not.toBe(null)
  })

  it('見出し行の作業項目名ラベルを表示する', () => {
    renderPanel()
    expect(screen.getByText(t('schedule.columns.title'))).not.toBe(null)
  })

  it('item.idに対応する修正案があればその行に点線の帯を表示する（単位5・D-57）', () => {
    renderPanel({ proposedBandByItemId: { 2: { start: '2026-11-15', end: '2026-11-20' } } })
    expect(screen.getAllByTestId('proposed-band')).toHaveLength(1)
  })

  it('未保存の新規行（item.idがnull）はproposedBandByItemIdに一致があっても帯を表示しない', () => {
    const newItem = { ...buildItems(1)[0], id: null, tempKey: 'temp:1' }
    renderPanel({ items: [newItem], proposedBandByItemId: { 1: { start: '2026-11-15', end: '2026-11-20' } } })
    expect(screen.queryAllByTestId('proposed-band')).toHaveLength(0)
  })

  it('frozenRowCount=0でも全行をスクロール領域として表示する', () => {
    renderPanel({ frozenRowCount: 0 })
    expect(screen.getAllByTestId('schedule-gantt-panel-row')).toHaveLength(3)
  })
})
