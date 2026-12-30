import { t } from '../../locales/t'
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
 * 行全体（ラベル列＋ガント帯）には名前付きグループ`group/row`を張り、マウスオーバー中の
 * 行の背景を変える（利用者指摘：どの行にカーソルが当たっているか視覚的に分かりづらい）。
 * `rowNumber`（表側と同じ1始まりの連番、`ScheduleGanttPanel`がitemsの並び順から算出）は
 * 同名の作業項目が複数あっても表の行と対応付けられるようにするため（利用者指摘）。
 */
export function ScheduleGanttPanelRow({
  item,
  rangeStartIso,
  dayWidthRem,
  ganttWidthRem,
  today,
  proposedBand,
  labelColumnWidthRem,
  rowNumber,
}: {
  item: ScheduleDraftItem
  rangeStartIso: string
  dayWidthRem: number
  ganttWidthRem: number
  today: string
  proposedBand: { start: string; end: string } | null
  labelColumnWidthRem: number
  rowNumber: number
}) {
  return (
    <div
      className="group/row flex h-10 items-stretch border-b border-border"
      data-testid="schedule-gantt-panel-row"
      data-item-key={item.key}
    >
      <Tooltip
        label={buildGanttLabelTooltip(item)}
        position="below"
        wrapperClassName="h-full shrink-0"
      >
        <div
          data-testid="schedule-gantt-row-label"
          className="flex h-full items-center gap-1 bg-surface p-1 text-xs text-text-primary group-hover/row:bg-surface-muted"
          style={{ width: `${labelColumnWidthRem}rem`, ...stickyStyle(0) }}
        >
          <span
            data-testid="schedule-gantt-row-number"
            aria-label={t('schedule.columns.rowNumberAria', { number: rowNumber })}
            className="shrink-0 text-text-muted"
          >
            {rowNumber}
          </span>
          <span className="min-w-0 truncate">{item.title}</span>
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
