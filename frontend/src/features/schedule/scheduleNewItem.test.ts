import { describe, expect, it } from 'vitest'
import { buildNewScheduleItem } from './scheduleNewItem'
import type { ScheduleDraft } from './scheduleDraftTypes'

const COLUMNS: ScheduleDraft['columns'] = [{ key: 'id:5', id: 5, tempKey: null, name: '列A' }]

describe('buildNewScheduleItem', () => {
  it('既定値（本日の日付・未着手・空のcells）で新規行を組み立てる', () => {
    const item = buildNewScheduleItem(COLUMNS, '2026-12-08', 'row-1')
    expect(item).toEqual({
      key: 'temp:row-1',
      id: null,
      tempKey: 'row-1',
      title: '',
      description: null,
      plannedStartDate: '2026-12-08',
      plannedEndDate: '2026-12-08',
      status: 'NOT_STARTED',
      actualStartDate: null,
      actualEndDate: null,
      cells: { 'id:5': '' },
    })
  })

  it('todayがnullのときは日付を空文字列にする', () => {
    const item = buildNewScheduleItem([], null, 'row-2')
    expect(item.plannedStartDate).toBe('')
    expect(item.plannedEndDate).toBe('')
  })

  it('overridesで指定したフィールドだけ既定値を上書きする（CSV一括登録）', () => {
    const item = buildNewScheduleItem([], '2026-12-08', 'row-3', {
      title: '作業A',
      status: 'DONE',
      actualStartDate: '2026-12-01',
      actualEndDate: '2026-12-05',
    })
    expect(item.title).toBe('作業A')
    expect(item.status).toBe('DONE')
    expect(item.actualStartDate).toBe('2026-12-01')
    expect(item.actualEndDate).toBe('2026-12-05')
    expect(item.plannedStartDate).toBe('2026-12-08')
  })
})
