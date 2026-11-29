import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { PublishGanttRow } from './PublishGanttRow'

describe('PublishGanttRow', () => {
  it('予定帯のみ（未着手）は実績帯を描かない', () => {
    render(
      <PublishGanttRow
        item={{
          status: 'NOT_STARTED',
          planned_start_date: '2026-01-01',
          planned_end_date: '2026-01-05',
          actual_start_date: null,
          actual_end_date: null,
        }}
        rangeStartIso="2026-01-01"
        dayWidthRem={2}
        today="2026-01-03"
      />,
    )
    expect(screen.getByTestId('planned-band')).not.toBe(null)
    expect(screen.queryByTestId('actual-band')).toBe(null)
  })

  it('完了済みは実績帯を描く', () => {
    render(
      <PublishGanttRow
        item={{
          status: 'DONE',
          planned_start_date: '2026-01-01',
          planned_end_date: '2026-01-05',
          actual_start_date: '2026-01-01',
          actual_end_date: '2026-01-04',
        }}
        rangeStartIso="2026-01-01"
        dayWidthRem={2}
        today="2026-01-10"
      />,
    )
    const actualBand = screen.getByTestId('actual-band')
    expect(actualBand).not.toBe(null)
    expect(actualBand.className).toContain('bg-success')
  })
})
