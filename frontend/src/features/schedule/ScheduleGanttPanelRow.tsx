import { Tooltip } from '../../components/Tooltip'
import { ScheduleRowGanttCell } from './ScheduleRowGanttCell'
import { buildGanttLabelTooltip } from './scheduleGanttLabelTooltip'
import { stickyStyle } from './scheduleColumnLayout'
import type { ScheduleDraftItem } from './scheduleDraftTypes'

/**
 * ガントパネル（表とは別パネル、D-02改訂）の1行分。左に常時表示の作業項目名ラベル列
 * （ホバー不要でどの行か識別できるようにするため）、右に既存のガント部分
 * （`ScheduleRowGanttCell`、予定帯・実績帯・未判断の修正案の点線重ね）を並べる。
 * 表側（`ScheduleDataRow`）とは行の高さを同期しない（利用者確認済み、それぞれ独立した
 * 一覧でよい）ため、常に`h-10`の固定高さにする。ラベル列にマウスオーバーすると
 * 作業内容・状況・予定期間をTooltipで表示する（利用者指摘：項目名だけでは分からない）。
 */
export function ScheduleGanttPanelRow({
  item,
  rangeStartIso,
  dayWidthRem,
  ganttWidthRem,
  today,
  proposedBand,
  labelColumnWidthRem,
}: {
  item: ScheduleDraftItem
  rangeStartIso: string
  dayWidthRem: number
  ganttWidthRem: number
  today: string
  proposedBand: { start: string; end: string } | null
  labelColumnWidthRem: number
}) {
  return (
    <div
      className="flex h-10 items-stretch border-b border-border"
      data-testid="schedule-gantt-panel-row"
      data-item-key={item.key}
    >
      <Tooltip
        label={buildGanttLabelTooltip(item)}
        position="below"
        wrapperClassName="h-full shrink-0"
      >
        <div
          className="flex h-full items-center truncate bg-surface p-1 text-xs text-text-primary"
          style={{ width: `${labelColumnWidthRem}rem`, ...stickyStyle(0) }}
        >
          {item.title}
        </div>
      </Tooltip>

      <ScheduleRowGanttCell
        item={item}
        rangeStartIso={rangeStartIso}
        dayWidthRem={dayWidthRem}
        ganttWidthRem={ganttWidthRem}
        today={today}
        proposedBand={proposedBand}
      />
    </div>
  )
}
