/** 分析画面「読書記録」タブ。専用テストが無かったため新規に追加する
 * （2026-12-29、コードレビュー指摘）。 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import { t } from '../../locales/t'
import { apiErrorMessage } from '../../api/client'
import { renderWithProviders } from '../../test/renderWithProviders'
import { ReadingLogHistoryTab } from './ReadingLogHistoryTab'

const getReadingLogAnalytics = vi.hoisted(() => vi.fn())
vi.mock('../../api/analytics', async () => {
  const actual = await vi.importActual<typeof import('../../api/analytics')>('../../api/analytics')
  return { ...actual, getReadingLogAnalytics }
})

describe('ReadingLogHistoryTab', () => {
  beforeEach(() => {
    getReadingLogAnalytics.mockReset()
  })

  it('shows the loading message while fetching', () => {
    getReadingLogAnalytics.mockReturnValue(new Promise(() => {}))
    renderWithProviders(<ReadingLogHistoryTab goalId={1} />)

    expect(screen.getByText(t('common.loading'))).toBeDefined()
  })

  it('shows the error message when fetching fails', async () => {
    const error = new Error('取得失敗')
    getReadingLogAnalytics.mockRejectedValue(error)
    renderWithProviders(<ReadingLogHistoryTab goalId={1} />)

    expect(await screen.findByText(apiErrorMessage(error))).toBeDefined()
  })

  it('shows the empty message when there are no records', async () => {
    getReadingLogAnalytics.mockResolvedValue([])
    renderWithProviders(<ReadingLogHistoryTab goalId={1} />)

    expect(await screen.findByText(t('analytics.readingLog.empty'))).toBeDefined()
  })

  it('lists each record with its date, recall body, and current page when present', async () => {
    getReadingLogAnalytics.mockResolvedValue([
      { record_date: '2026-12-01', recall_body: '第3章まで読んだ', current_page: 80 },
      { record_date: '2026-12-02', recall_body: '休憩した', current_page: null },
    ])
    renderWithProviders(<ReadingLogHistoryTab goalId={1} />)

    expect(await screen.findByText('第3章まで読んだ')).toBeDefined()
    expect(screen.getByText('2026-12-01')).toBeDefined()
    expect(screen.getByText(t('analytics.readingLog.currentPageLabel', { page: 80 }))).toBeDefined()
    expect(screen.getByText('休憩した')).toBeDefined()
  })

  it('omits the current page line when current_page is null', async () => {
    getReadingLogAnalytics.mockResolvedValue([
      { record_date: '2026-12-02', recall_body: '休憩した', current_page: null },
    ])
    renderWithProviders(<ReadingLogHistoryTab goalId={1} />)

    await screen.findByText('休憩した')
    expect(screen.queryByText(/現在ページ/)).toBe(null)
  })
})
