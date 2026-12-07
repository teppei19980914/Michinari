import { describe, expect, it } from 'vitest'
import { ganttRelevantSignature, toGanttItems } from './scheduleGanttItemAdapter'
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

describe('toGanttItems', () => {
  it('ドラフトのcamelCaseをガント座標計算用のsnake_caseへ変換する', () => {
    expect(toGanttItems([item])).toEqual([
      {
        status: 'NOT_STARTED',
        planned_start_date: '2026-11-01',
        planned_end_date: '2026-11-10',
        actual_start_date: null,
        actual_end_date: null,
      },
    ])
  })
})

describe('ganttRelevantSignature', () => {
  it('座標に影響する値が同じなら同じ文字列になる', () => {
    expect(ganttRelevantSignature([item])).toBe(ganttRelevantSignature([{ ...item }]))
  })

  it('作業項目名など座標に影響しない値が変わっても同じ文字列になる', () => {
    expect(ganttRelevantSignature([item])).toBe(
      ganttRelevantSignature([{ ...item, title: '別の作業名', description: '内容' }]),
    )
  })

  it('予定開始日が変わると異なる文字列になる', () => {
    expect(ganttRelevantSignature([item])).not.toBe(
      ganttRelevantSignature([{ ...item, plannedStartDate: '2026-11-02' }]),
    )
  })
})
