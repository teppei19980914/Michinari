import { t } from '../../locales/t'
import { formatDateTick } from '../analytics/formatPeriod'
import type { ScheduleDraftItem } from './scheduleDraftTypes'

/**
 * ガントパネルの作業項目名ラベル列（左端固定列）にマウスオーバーした際のツールチップ文言
 * （利用者指摘：作業項目名だけでは作業内容・予定期間が分からない）。ガント帯の
 * `ScheduleGanttRow.buildTooltipLabel`と役割が異なる（あちらは予定・実績帯の遅れ中心、
 * こちらは作業項目そのものの内容確認が目的）ため、文言キーは分けるが同じ`Tooltip`
 * コンポーネントを再利用する。
 */
export function buildGanttLabelTooltip(item: ScheduleDraftItem): string {
  const descriptionText =
    item.description && item.description.trim() !== ''
      ? item.description
      : t('schedule.gantt.tooltip.noDescriptionText')

  return [
    item.title,
    t('schedule.gantt.tooltip.status', { status: t(`schedule.status.${item.status}`) }),
    t('schedule.gantt.tooltip.planned', {
      start: formatDateTick(item.plannedStartDate),
      end: formatDateTick(item.plannedEndDate),
    }),
    t('schedule.gantt.tooltip.description', { text: descriptionText }),
  ].join('\n')
}
