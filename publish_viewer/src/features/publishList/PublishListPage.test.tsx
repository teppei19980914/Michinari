import { describe, expect, it, vi } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { PublishListPage } from './PublishListPage'
import { renderWithProviders } from '../../test/renderWithProviders'
import { ganttListItemFixture, vocabListItemFixture } from '../../test/fixtures'
import * as viewApi from '../../api/view'

vi.mock('../../api/view')

describe('PublishListPage', () => {
  it('読み込み中は両セクションにローディングを表示する', () => {
    vi.mocked(viewApi.listGanttSnapshots).mockReturnValue(new Promise(() => {}))
    vi.mocked(viewApi.listVocabDecks).mockReturnValue(new Promise(() => {}))
    renderWithProviders(<PublishListPage />)
    expect(screen.getAllByRole('status')).toHaveLength(2)
  })

  it('一覧が空の場合は空の案内を表示する', async () => {
    vi.mocked(viewApi.listGanttSnapshots).mockResolvedValue([])
    vi.mocked(viewApi.listVocabDecks).mockResolvedValue([])
    renderWithProviders(<PublishListPage />)
    expect(await screen.findByText('公開されているガントチャートはありません')).not.toBe(null)
    expect(screen.getByText('公開されている単語帳はありません')).not.toBe(null)
  })

  it('一覧にデータがあればリンクを表示する', async () => {
    vi.mocked(viewApi.listGanttSnapshots).mockResolvedValue([
      ganttListItemFixture({ id: 5, goal_name: '資格A' }),
    ])
    vi.mocked(viewApi.listVocabDecks).mockResolvedValue([
      vocabListItemFixture({ id: 9, deck_name: '英単語' }),
    ])
    renderWithProviders(<PublishListPage />)
    expect((await screen.findByRole('link', { name: '資格A' })).getAttribute('href')).toBe('/gantt/5')
    expect(screen.getByRole('link', { name: '英単語' }).getAttribute('href')).toBe('/vocab/9')
  })

  it('同名の公開対象を判別できるよう、更新日・カード件数を添える（D-13）', async () => {
    vi.mocked(viewApi.listGanttSnapshots).mockResolvedValue([
      ganttListItemFixture({ id: 5, goal_name: '資格A', updated_at: '2026-03-04T12:00:00Z' }),
    ])
    vi.mocked(viewApi.listVocabDecks).mockResolvedValue([
      vocabListItemFixture({
        id: 9,
        deck_name: '英単語',
        card_count: 42,
        updated_at: '2026-03-05T09:00:00Z',
      }),
    ])
    renderWithProviders(<PublishListPage />)
    expect(await screen.findByText('更新日: 2026-03-04')).not.toBe(null)
    expect(screen.getByText(/42件/)).not.toBe(null)
    expect(screen.getByText(/更新日: 2026-03-05/)).not.toBe(null)
  })

  it('取得に失敗した場合は両セクションにエラー表示＋再試行ボタンを出し、再試行で再取得する', async () => {
    vi.mocked(viewApi.listGanttSnapshots).mockRejectedValue(new Error('fail'))
    vi.mocked(viewApi.listVocabDecks).mockRejectedValue(new Error('fail'))
    renderWithProviders(<PublishListPage />)
    await waitFor(() => expect(screen.getAllByRole('alert')).toHaveLength(2))
    const retryButtons = screen.getAllByRole('button', { name: '再試行' })
    expect(retryButtons).toHaveLength(2)
    const ganttCallsBefore = vi.mocked(viewApi.listGanttSnapshots).mock.calls.length
    const vocabCallsBefore = vi.mocked(viewApi.listVocabDecks).mock.calls.length
    await userEvent.click(retryButtons[0])
    await userEvent.click(retryButtons[1])
    expect(vi.mocked(viewApi.listGanttSnapshots).mock.calls.length).toBeGreaterThan(ganttCallsBefore)
    expect(vi.mocked(viewApi.listVocabDecks).mock.calls.length).toBeGreaterThan(vocabCallsBefore)
  })
})
