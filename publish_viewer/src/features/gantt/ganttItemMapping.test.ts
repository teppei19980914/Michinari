import { describe, expect, it } from 'vitest'
import { toScheduleGanttItems } from './ganttItemMapping'

describe('toScheduleGanttItems', () => {
  it('nullの実績日をnullのまま、statusをそのまま変換する', () => {
    const result = toScheduleGanttItems([
      {
        local_item_id: 1,
        title: '第1章',
        description: null,
        planned_start_date: '2026-01-01',
        planned_end_date: '2026-01-10',
        status: 'NOT_STARTED',
        actual_start_date: null,
        actual_end_date: null,
        display_order: 0,
      },
    ])
    expect(result).toEqual([
      {
        status: 'NOT_STARTED',
        planned_start_date: '2026-01-01',
        planned_end_date: '2026-01-10',
        actual_start_date: null,
        actual_end_date: null,
      },
    ])
  })

  it('実績日が設定されている場合はそのまま引き継ぐ', () => {
    const result = toScheduleGanttItems([
      {
        local_item_id: 2,
        title: '第2章',
        description: null,
        planned_start_date: '2026-01-11',
        planned_end_date: '2026-01-20',
        status: 'DONE',
        actual_start_date: '2026-01-11',
        actual_end_date: '2026-01-19',
        display_order: 1,
      },
    ])
    expect(result[0].actual_start_date).toBe('2026-01-11')
    expect(result[0].actual_end_date).toBe('2026-01-19')
  })
})
