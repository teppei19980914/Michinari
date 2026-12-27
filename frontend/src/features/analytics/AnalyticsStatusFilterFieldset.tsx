import { t } from '../../locales/t'
import {
  ANALYTICS_STATUS_FILTER_OPTIONS,
  analyticsStatusFilterLabelKey,
  type AnalyticsStatusFilter,
} from './selectableAnalyticsGoals'

type AnalyticsStatusFilterFieldsetProps = {
  selectedStatuses: ReadonlySet<AnalyticsStatusFilter>
  onToggle: (status: AnalyticsStatusFilter) => void
}

/** 分析タブ（SC-09）の状態フィルタ（進行中／一時停止／完了（結果あり）／中断（結果なし）／
 * アーカイブ済みの5択チェックボックス、仕様書6.8 1.1改86）。AnalyticsPageから分離し、
 * 関数の行数を抑える（CODING_RULES.md、max-lines-per-function）。 */
export function AnalyticsStatusFilterFieldset({
  selectedStatuses,
  onToggle,
}: AnalyticsStatusFilterFieldsetProps) {
  return (
    <fieldset className="flex flex-wrap items-center gap-3 text-sm text-text-muted">
      <legend className="mb-1 w-full text-xs text-text-faint">
        {t('analytics.statusFilter.label')}
      </legend>
      {ANALYTICS_STATUS_FILTER_OPTIONS.map((status) => (
        <label key={status} className="flex items-center gap-1.5">
          <input
            type="checkbox"
            checked={selectedStatuses.has(status)}
            onChange={() => onToggle(status)}
          />
          {t(analyticsStatusFilterLabelKey(status))}
        </label>
      ))}
    </fieldset>
  )
}
