/** 分析画面「業務記録」タブ。ReadingLogHistoryTabと同じ構造（Material非依存の一覧表示）の
 * 仕事目標版で、専用テストが無かったため新規に追加する（2026-12-29、コードレビュー指摘）。 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import { t } from '../../locales/t'
import { apiErrorMessage } from '../../api/client'
import { renderWithProviders } from '../../test/renderWithProviders'
import { WorkLogHistoryTab } from './WorkLogHistoryTab'

const getWorkLogAnalytics = vi.hoisted(() => vi.fn())
vi.mock('../../api/analytics', async () => {
  const actual = await vi.importActual<typeof import('../../api/analytics')>('../../api/analytics')
  return { ...actual, getWorkLogAnalytics }
})

describe('WorkLogHistoryTab', () => {
  beforeEach(() => {
    getWorkLogAnalytics.mockReset()
  })

  it('shows the loading message while fetching', () => {
    getWorkLogAnalytics.mockReturnValue(new Promise(() => {}))
    renderWithProviders(<WorkLogHistoryTab goalId={1} />)

    expect(screen.getByText(t('common.loading'))).toBeDefined()
  })

  it('shows the error message when fetching fails', async () => {
    const error = new Error('取得失敗')
    getWorkLogAnalytics.mockRejectedValue(error)
    renderWithProviders(<WorkLogHistoryTab goalId={1} />)

    expect(await screen.findByText(apiErrorMessage(error))).toBeDefined()
  })

  it('shows the empty message when there are no records', async () => {
    getWorkLogAnalytics.mockResolvedValue([])
    renderWithProviders(<WorkLogHistoryTab goalId={1} />)

    expect(await screen.findByText(t('analytics.workLog.empty'))).toBeDefined()
  })

  it('lists each record with its date and body', async () => {
    getWorkLogAnalytics.mockResolvedValue([
      { record_date: '2026-12-01', body: '案件Aの見積を作成した' },
      { record_date: '2026-12-02', body: '案件Bの打ち合わせに参加した' },
    ])
    renderWithProviders(<WorkLogHistoryTab goalId={1} />)

    expect(await screen.findByText('案件Aの見積を作成した')).toBeDefined()
    expect(screen.getByText('2026-12-01')).toBeDefined()
    expect(screen.getByText('案件Bの打ち合わせに参加した')).toBeDefined()
    expect(screen.getByText('2026-12-02')).toBeDefined()
  })
})
