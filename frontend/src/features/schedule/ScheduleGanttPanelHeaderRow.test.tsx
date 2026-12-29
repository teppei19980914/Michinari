import { afterEach, describe, expect, it } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import { t } from '../../locales/t'
import { ScheduleGanttPanelHeaderRow } from './ScheduleGanttPanelHeaderRow'

describe('ScheduleGanttPanelHeaderRow', () => {
  afterEach(() => {
    cleanup()
  })

  it('作業項目名ラベルの見出しと日付見出しを表示する', () => {
    render(
      <ScheduleGanttPanelHeaderRow
        range={{ startIso: '2026-11-01', endIso: '2026-11-05' }}
        dayWidthRem={2}
        holidayIsoDates={new Set()}
        holidayYearFrom={1955}
        holidayYearTo={2027}
        labelColumnWidthRem={10}
      />,
    )
    expect(screen.getByText(t('schedule.columns.title'))).not.toBe(null)
    expect(screen.getByText('1')).not.toBe(null)
  })

  it('祝日収録範囲外の年は注記を表示する（D-45）', () => {
    render(
      <ScheduleGanttPanelHeaderRow
        range={{ startIso: '2026-11-01', endIso: '2026-11-05' }}
        dayWidthRem={2}
        holidayIsoDates={new Set()}
        holidayYearFrom={null}
        holidayYearTo={null}
        labelColumnWidthRem={10}
      />,
    )
    expect(screen.getByText(t('schedule.gantt.uncoveredYearNotice', { year: 2026 }))).not.toBe(null)
  })

  it('ラベル見出しは横スクロールしても隠れないようsticky固定かつ背景を不透明にする（利用者指摘）', () => {
    render(
      <ScheduleGanttPanelHeaderRow
        range={{ startIso: '2026-11-01', endIso: '2026-11-05' }}
        dayWidthRem={2}
        holidayIsoDates={new Set()}
        holidayYearFrom={1955}
        holidayYearTo={2027}
        labelColumnWidthRem={10}
      />,
    )
    const label = screen.getByText(t('schedule.columns.title'))
    expect(label.style.position).toBe('sticky')
    expect(label.style.left).toBe('0rem')
    expect(label.className).toContain('bg-surface-muted')
  })

  it('ラベル見出しの幅は呼び出し元が渡した値になる', () => {
    render(
      <ScheduleGanttPanelHeaderRow
        range={{ startIso: '2026-11-01', endIso: '2026-11-05' }}
        dayWidthRem={2}
        holidayIsoDates={new Set()}
        holidayYearFrom={1955}
        holidayYearTo={2027}
        labelColumnWidthRem={16}
      />,
    )
    expect(screen.getByText(t('schedule.columns.title')).style.width).toBe('16rem')
  })
})
