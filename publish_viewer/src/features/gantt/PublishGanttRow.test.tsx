import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { PublishGanttRow } from './PublishGanttRow'
import type { ScheduleGanttItemInput } from 'schedule-gantt-shared'

function renderRow(
  overrides: Partial<Parameters<typeof PublishGanttRow>[0]> & { item: ScheduleGanttItemInput },
) {
  return render(
    <PublishGanttRow
      rangeStartIso="2026-01-01"
      dayWidthRem={2}
      today="2026-01-03"
      isHighlighted={false}
      onMouseEnter={vi.fn()}
      onMouseLeave={vi.fn()}
      {...overrides}
    />,
  )
}

describe('PublishGanttRow', () => {
  it('予定帯のみ（未着手）は実績帯を描かない', () => {
    renderRow({
      item: {
        status: 'NOT_STARTED',
        planned_start_date: '2026-01-01',
        planned_end_date: '2026-01-05',
        actual_start_date: null,
        actual_end_date: null,
      },
    })
    expect(screen.getByTestId('planned-band')).not.toBe(null)
    expect(screen.queryByTestId('actual-band')).toBe(null)
  })

  it('完了済みは実績帯を描く', () => {
    renderRow({
      item: {
        status: 'DONE',
        planned_start_date: '2026-01-01',
        planned_end_date: '2026-01-05',
        actual_start_date: '2026-01-01',
        actual_end_date: '2026-01-04',
      },
      today: '2026-01-10',
    })
    const actualBand = screen.getByTestId('actual-band')
    expect(actualBand).not.toBe(null)
    expect(actualBand.className).toContain('bg-success')
  })

  it('進行中で予定終了日を過ぎていれば遅れの印を描く（D-11）', () => {
    renderRow({
      item: {
        status: 'IN_PROGRESS',
        planned_start_date: '2026-01-01',
        planned_end_date: '2026-01-05',
        actual_start_date: '2026-01-01',
        actual_end_date: null,
      },
      today: '2026-01-08',
    })
    const delayMark = screen.getByTestId('delay-mark')
    expect(delayMark).not.toBe(null)
    expect(delayMark.title).toBe('予定より3日遅れ')
  })

  it('未着手で予定開始日を過ぎていれば開始の遅れの印を描く（D-11）', () => {
    renderRow({
      item: {
        status: 'NOT_STARTED',
        planned_start_date: '2026-01-01',
        planned_end_date: '2026-02-01',
        actual_start_date: null,
        actual_end_date: null,
      },
    })
    const delayMark = screen.getByTestId('delay-mark')
    expect(delayMark.title).toBe('予定開始から2日遅れ（未着手）')
  })

  it('完了していて予定内に終わっていれば遅れの印を描かない', () => {
    renderRow({
      item: {
        status: 'DONE',
        planned_start_date: '2026-01-01',
        planned_end_date: '2026-01-05',
        actual_start_date: '2026-01-01',
        actual_end_date: '2026-01-04',
      },
      today: '2026-01-10',
    })
    expect(screen.queryByTestId('delay-mark')).toBe(null)
  })

  it('isHighlightedがtrueのときだけ背景を変える（利用者指摘：マウスオーバー中の行が視覚的に分かりづらい）', () => {
    const item: ScheduleGanttItemInput = {
      status: 'NOT_STARTED',
      planned_start_date: '2026-01-01',
      planned_end_date: '2026-01-05',
      actual_start_date: null,
      actual_end_date: null,
    }
    const { container, rerender } = renderRow({ item, isHighlighted: false })
    expect((container.firstChild as HTMLElement).className).not.toContain('bg-surface-muted')

    rerender(
      <PublishGanttRow
        item={item}
        rangeStartIso="2026-01-01"
        dayWidthRem={2}
        today="2026-01-03"
        isHighlighted
        onMouseEnter={vi.fn()}
        onMouseLeave={vi.fn()}
      />,
    )
    expect((container.firstChild as HTMLElement).className).toContain('bg-surface-muted')
  })

  it('マウスオーバー・アウトでonMouseEnter/onMouseLeaveを呼ぶ', async () => {
    const onMouseEnter = vi.fn()
    const onMouseLeave = vi.fn()
    renderRow({
      item: {
        status: 'NOT_STARTED',
        planned_start_date: '2026-01-01',
        planned_end_date: '2026-01-05',
        actual_start_date: null,
        actual_end_date: null,
      },
      onMouseEnter,
      onMouseLeave,
    })
    const row = screen.getByTestId('planned-band').parentElement as HTMLElement
    await userEvent.hover(row)
    expect(onMouseEnter).toHaveBeenCalledTimes(1)
    await userEvent.unhover(row)
    expect(onMouseLeave).toHaveBeenCalledTimes(1)
  })
})
