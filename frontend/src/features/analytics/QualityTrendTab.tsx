import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { t } from '../../locales/t'
import { Card } from '../../components/Card'
import { apiErrorMessage } from '../../api/client'
import { getQualityAnalytics, type Granularity } from '../../api/analytics'
import { cycleSeriesColor, resolveGridLineColor, THRESHOLD_LINE_COLOR } from './chartColors'
import { formatAxisNumber, formatPeriodLabel } from './formatPeriod'
import { QUERY_KEYS } from '../../constants/queryKeys'

const GRANULARITIES: Granularity[] = ['DAY', 'WEEK', 'MONTH']

type QualityTrendTabProps = { goalId: number }

/** 分析画面「品質推移」タブ（仕様書6.8、ANL-01〜03）。粒度切替・合格基準線を教材ごとに
 * 表示する。グルーピング単位は周回番号→記録日に変更した（開発Todo_資格試験教材分量廃止・
 * スケジュール統合_v1.0 D-15、教材分量の廃止により周回の概念自体が無くなったため）。 */
export function QualityTrendTab({ goalId }: QualityTrendTabProps) {
  const [granularity, setGranularity] = useState<Granularity>('WEEK')
  const query = useQuery({
    queryKey: QUERY_KEYS.analyticsQuality(goalId, granularity),
    queryFn: () => getQualityAnalytics(goalId, granularity),
  })

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center gap-2">
        <span className="text-sm text-text-muted">{t('analytics.quality.granularityLabel')}</span>
        <div className="flex gap-1">
          {GRANULARITIES.map((g) => (
            <button
              key={g}
              type="button"
              onClick={() => setGranularity(g)}
              className={`rounded px-2 py-1 text-sm ${
                granularity === g ? 'bg-accent text-white' : 'bg-surface-muted text-text-secondary'
              }`}
            >
              {t(`settings.display.granularity.${g}`)}
            </button>
          ))}
        </div>
      </div>

      {query.isLoading && <p className="text-sm text-text-faint">{t('common.loading')}</p>}
      {query.isError && <p className="text-sm text-danger-text">{apiErrorMessage(query.error)}</p>}

      {query.data && query.data.materials.length === 0 && (
        <p className="text-sm text-text-faint">{t('analytics.materialEmpty')}</p>
      )}

      {query.data?.materials.map((material) => (
        <Card key={material.material_id}>
          <h3 className="mb-2 font-medium text-text-primary">{material.material_name}</h3>
          {material.points.length === 0 ? (
            <p className="text-sm text-text-faint">{t('analytics.quality.noData')}</p>
          ) : (
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={material.points}>
                <CartesianGrid stroke={resolveGridLineColor()} vertical={false} />
                <XAxis
                  dataKey="period_start"
                  tickFormatter={(value: string) => formatPeriodLabel(value, granularity)}
                  tick={{ fontSize: 12 }}
                />
                <YAxis domain={[0, 100]} tick={{ fontSize: 12 }} tickFormatter={formatAxisNumber} />
                <Tooltip
                  labelFormatter={(value) => formatPeriodLabel(String(value), granularity)}
                />
                {material.passing_score !== null && (
                  <ReferenceLine
                    y={material.passing_score}
                    stroke={THRESHOLD_LINE_COLOR}
                    strokeDasharray="4 4"
                    label={{
                      value: t('analytics.quality.passingScoreLegend'),
                      position: 'insideTopRight',
                      fontSize: 12,
                    }}
                  />
                )}
                <Line
                  type="monotone"
                  dataKey="value"
                  stroke={cycleSeriesColor(0)}
                  strokeWidth={2}
                  dot={{ r: 4 }}
                  connectNulls
                />
              </LineChart>
            </ResponsiveContainer>
          )}
        </Card>
      ))}
    </div>
  )
}
