import { t } from '../../locales/t'

export const GANTT_ZOOM_MIN = 0.5
export const GANTT_ZOOM_MAX = 2
export const GANTT_ZOOM_STEP = 0.25
export const GANTT_ZOOM_DEFAULT = 1

/** ガント帯の表示密度を調整するズームスライダー（開発Todo_Web版問題集・ガント充実_v1.0
 * D-12）。閲覧専用（D-06）のため表示のみの変更で、データの追加・再取得は発生しない。
 * `PublishGanttPage`が1日あたりの幅の下限・上限（`DAY_WIDTH_MIN_REM`/`DAY_WIDTH_MAX_REM`）に
 * この値を乗じて`useScheduleGridGeometry`へ渡す。 */
export function GanttZoomControl({
  value,
  onChange,
}: {
  value: number
  onChange: (value: number) => void
}) {
  return (
    <label className="flex items-center gap-2 text-sm text-text-secondary">
      {t('gantt.zoomLabel')}
      <input
        type="range"
        min={GANTT_ZOOM_MIN}
        max={GANTT_ZOOM_MAX}
        step={GANTT_ZOOM_STEP}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
      />
    </label>
  )
}
