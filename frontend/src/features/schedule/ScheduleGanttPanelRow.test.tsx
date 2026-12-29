import { afterEach, describe, expect, it } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import { t } from '../../locales/t'
import { ScheduleGanttPanelRow } from './ScheduleGanttPanelRow'
import type { ScheduleDraftItem } from './scheduleDraftTypes'

const item: ScheduleDraftItem = {
  key: 'id:1',
  id: 1,
  tempKey: null,
  title: '作業A',
  description: null,
  plannedStartDate: '2026-11-01',
  plannedEndDate: '2026-11-10',
  status: 'NOT_STARTED',
  actualStartDate: null,
  actualEndDate: null,
  cells: {},
}

function renderRow(overrides: Partial<Parameters<typeof ScheduleGanttPanelRow>[0]> = {}) {
  return render(
    <ScheduleGanttPanelRow
      item={item}
      rangeStartIso="2026-10-25"
      dayWidthRem={2}
      ganttWidthRem={40}
      today="2026-11-23"
      proposedBand={null}
      labelColumnWidthRem={10}
      {...overrides}
    />,
  )
}

afterEach(() => {
  cleanup()
})

describe('ScheduleGanttPanelRow', () => {
  it('常時表示の作業項目名ラベルとガント帯を1行として表示する', () => {
    renderRow()
    expect(screen.getByText('作業A')).not.toBe(null)
    expect(screen.getByTestId('planned-band')).not.toBe(null)
  })

  it('未判断の修正案がある行は点線の帯を重ねて表示する（単位5・D-57）', () => {
    renderRow({ proposedBand: { start: '2026-11-15', end: '2026-11-20' } })
    expect(screen.getByTestId('proposed-band')).not.toBe(null)
  })

  it('修正案が無い行には点線の帯を表示しない', () => {
    renderRow({ proposedBand: null })
    expect(screen.queryByTestId('proposed-band')).toBe(null)
  })

  it('ラベル列の幅は呼び出し元が渡した値になる（利用者指摘：長い項目名が見切れる対策）', () => {
    renderRow({ labelColumnWidthRem: 16 })
    expect(screen.getByText('作業A').style.width).toBe('16rem')
  })

  it('ラベル列は横スクロールしても隠れないようsticky固定かつ背景を不透明にする（利用者指摘）', () => {
    renderRow()
    const label = screen.getByText('作業A')
    expect(label.style.position).toBe('sticky')
    expect(label.style.left).toBe('0rem')
    expect(label.className).toContain('bg-surface')
  })

  it('ラベルにマウスオーバーすると作業内容・状況・予定期間のツールチップが見える', () => {
    // ガント帯側（ScheduleGanttRow）も別途role="tooltip"を持つため、ラベル列側の
    // ツールチップ（作業項目名を含む方）をテキスト内容で特定する。
    renderRow()
    const labelTooltip = screen
      .getAllByRole('tooltip')
      .find((el) => el.textContent?.includes(t('schedule.status.NOT_STARTED')))
    expect(labelTooltip?.textContent).toContain('11/1')
  })
})
