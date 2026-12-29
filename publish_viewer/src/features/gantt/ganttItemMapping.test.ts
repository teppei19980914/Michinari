import { describe, expect, it } from 'vitest'
import { t } from '../../locales/t'
import { buildGanttLabelTitle, toScheduleGanttItems } from './ganttItemMapping'
import type { GanttItem } from './ganttItemMapping'

const baseItem: GanttItem = {
  local_item_id: 1,
  title: '第1章',
  description: null,
  planned_start_date: '2026-01-01',
  planned_end_date: '2026-01-10',
  status: 'NOT_STARTED',
  actual_start_date: null,
  actual_end_date: null,
  display_order: 0,
}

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

describe('buildGanttLabelTitle', () => {
  it('作業項目名・状況・予定期間・作業内容を含む', () => {
    const title = buildGanttLabelTitle({ ...baseItem, description: '過去問を解く' })
    expect(title).toContain(baseItem.title)
    expect(title).toContain(t('gantt.status.NOT_STARTED'))
    expect(title).toContain('2026-01-01')
    expect(title).toContain('2026-01-10')
    expect(title).toContain('過去問を解く')
  })

  it('作業内容が未入力・空白の場合は未入力文言になる', () => {
    expect(buildGanttLabelTitle({ ...baseItem, description: null })).toContain(
      t('gantt.tooltip.noDescriptionText'),
    )
    expect(buildGanttLabelTitle({ ...baseItem, description: '   ' })).toContain(
      t('gantt.tooltip.noDescriptionText'),
    )
  })
})
