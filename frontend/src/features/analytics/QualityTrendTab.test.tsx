/** 品質推移タブ（開発Todo_資格試験教材分量廃止・スケジュール統合_v1.0 D-15）。グルーピング
 * 単位が周回番号→記録日に変わった後の表示（教材0件・データ0件・合格基準線の有無）を固定する。 */
import type { ReactNode } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { t } from '../../locales/t'
import { apiErrorMessage } from '../../api/client'
import { renderWithProviders } from '../../test/renderWithProviders'
import { QualityTrendTab } from './QualityTrendTab'

const getQualityAnalytics = vi.hoisted(() => vi.fn())
vi.mock('../../api/analytics', async () => {
  const actual = await vi.importActual<typeof import('../../api/analytics')>('../../api/analytics')
  return { ...actual, getQualityAnalytics }
})

// recharts の ResponsiveContainer は jsdom 上では実寸（0px）しか取れず内部のLine/ReferenceLine
// を描画しないため、合格基準線の出し分け（分岐そのものが今回の主眼、D-15）だけを検証できる
// 最小限のスタブに置き換える。XAxis/TooltipはtickFormatter/labelFormatterを実際に呼び出し、
// QualityTrendTab側が持つ軸ラベル整形（粒度に応じた表示）の分岐を検証できるようにする。
vi.mock('recharts', () => ({
  ResponsiveContainer: ({ children }: { children: ReactNode }) => <div>{children}</div>,
  LineChart: ({ children }: { children: ReactNode }) => <div>{children}</div>,
  CartesianGrid: () => null,
  XAxis: ({ tickFormatter }: { tickFormatter: (value: string) => string }) => (
    <span>{tickFormatter('2026-03-09')}</span>
  ),
  YAxis: () => null,
  Tooltip: ({ labelFormatter }: { labelFormatter: (value: string) => string }) => (
    <span>{labelFormatter('2026-03-09')}</span>
  ),
  Line: () => null,
  ReferenceLine: ({ label }: { label: { value: string } }) => <span>{label.value}</span>,
}))

describe('QualityTrendTab', () => {
  beforeEach(() => {
    getQualityAnalytics.mockReset()
  })

  it('shows the error message when fetching fails', async () => {
    const error = new Error('取得失敗')
    getQualityAnalytics.mockRejectedValue(error)
    renderWithProviders(<QualityTrendTab goalId={1} />)

    expect(await screen.findByText(apiErrorMessage(error))).toBeDefined()
  })

  it('shows the material-empty message when there are no materials', async () => {
    getQualityAnalytics.mockResolvedValue({ granularity: 'WEEK', materials: [] })
    renderWithProviders(<QualityTrendTab goalId={1} />)

    expect(await screen.findByText(t('analytics.materialEmpty'))).toBeDefined()
  })

  it('shows the no-data message for a material with no points', async () => {
    getQualityAnalytics.mockResolvedValue({
      granularity: 'WEEK',
      materials: [
        { material_id: 1, material_name: '過去問集', passing_score: null, points: [] },
      ],
    })
    renderWithProviders(<QualityTrendTab goalId={1} />)

    expect(await screen.findByText('過去問集')).toBeDefined()
    expect(screen.getByText(t('analytics.quality.noData'))).toBeDefined()
  })

  it('shows the passing-score legend only when passing_score is not null', async () => {
    getQualityAnalytics.mockResolvedValue({
      granularity: 'WEEK',
      materials: [
        {
          material_id: 1,
          material_name: '合格基準あり',
          passing_score: 70,
          points: [{ period_start: '2026-03-09', value: 80, sample_count: 2 }],
        },
        {
          material_id: 2,
          material_name: '合格基準なし',
          passing_score: null,
          points: [{ period_start: '2026-03-09', value: 60, sample_count: 1 }],
        },
      ],
    })
    renderWithProviders(<QualityTrendTab goalId={1} />)

    await screen.findByText('合格基準あり')
    expect(screen.getAllByText(t('analytics.quality.passingScoreLegend'))).toHaveLength(1)
  })

  it('refetches with the selected granularity when a granularity button is clicked', async () => {
    getQualityAnalytics.mockResolvedValue({ granularity: 'WEEK', materials: [] })
    renderWithProviders(<QualityTrendTab goalId={1} />)
    await screen.findByText(t('analytics.materialEmpty'))

    await userEvent.click(screen.getByText(t('settings.display.granularity.DAY')))

    await waitFor(() => {
      expect(getQualityAnalytics).toHaveBeenCalledWith(1, 'DAY')
    })
  })
})
