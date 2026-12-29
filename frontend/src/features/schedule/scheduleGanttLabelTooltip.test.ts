import { describe, expect, it } from 'vitest'
import { t } from '../../locales/t'
import { buildGanttLabelTooltip } from './scheduleGanttLabelTooltip'
import type { ScheduleDraftItem } from './scheduleDraftTypes'

const baseItem: ScheduleDraftItem = {
  key: 'id:1',
  id: 1,
  tempKey: null,
  title: 'フェーズ1：受験資格の獲得',
  description: null,
  plannedStartDate: '2026-11-01',
  plannedEndDate: '2026-11-10',
  status: 'NOT_STARTED',
  actualStartDate: null,
  actualEndDate: null,
  cells: {},
}

describe('buildGanttLabelTooltip', () => {
  it('作業項目名・状況・予定期間・作業内容を含む', () => {
    const tooltip = buildGanttLabelTooltip({ ...baseItem, description: '過去問を解く' })
    expect(tooltip).toContain(baseItem.title)
    expect(tooltip).toContain(t('schedule.status.NOT_STARTED'))
    expect(tooltip).toContain('11/1')
    expect(tooltip).toContain('11/10')
    expect(tooltip).toContain('過去問を解く')
  })

  it('作業内容が未入力の場合は未入力文言になる', () => {
    const tooltip = buildGanttLabelTooltip({ ...baseItem, description: null })
    expect(tooltip).toContain(t('schedule.gantt.tooltip.noDescriptionText'))
  })

  it('作業内容が空白のみの場合も未入力扱いにする', () => {
    const tooltip = buildGanttLabelTooltip({ ...baseItem, description: '   ' })
    expect(tooltip).toContain(t('schedule.gantt.tooltip.noDescriptionText'))
  })
})
