import { describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route, Routes } from 'react-router-dom'
import { PublishVocabDeckPage } from './PublishVocabDeckPage'
import { renderWithProviders } from '../../test/renderWithProviders'
import { vocabDeckDetailFixture } from '../../test/fixtures'
import * as viewApi from '../../api/view'

vi.mock('../../api/view')

function renderDeckPage() {
  return renderWithProviders(
    <Routes>
      <Route path="/vocab/:deckId" element={<PublishVocabDeckPage />} />
    </Routes>,
    { initialEntries: ['/vocab/1'] },
  )
}

function renderDeckPageWithoutParam() {
  return renderWithProviders(
    <Routes>
      <Route path="/vocab-no-param" element={<PublishVocabDeckPage />} />
    </Routes>,
    { initialEntries: ['/vocab-no-param'] },
  )
}

describe('PublishVocabDeckPage', () => {
  it('取得失敗時はエラー表示を出し、再試行で再取得する', async () => {
    vi.mocked(viewApi.getVocabDeck).mockRejectedValue(new Error('fail'))
    renderDeckPage()
    expect(await screen.findByRole('alert')).not.toBe(null)
    const callsBefore = vi.mocked(viewApi.getVocabDeck).mock.calls.length
    await userEvent.click(screen.getByRole('button', { name: '再試行' }))
    expect(vi.mocked(viewApi.getVocabDeck).mock.calls.length).toBeGreaterThan(callsBefore)
  })

  it('読み込み中はローディングを表示する', () => {
    vi.mocked(viewApi.getVocabDeck).mockReturnValue(new Promise(() => {}))
    renderDeckPage()
    expect(screen.getByRole('status')).not.toBe(null)
  })

  it('URLにdeckIdが無い場合も空文字で取得を試みる（防御的分岐）', async () => {
    vi.mocked(viewApi.getVocabDeck).mockRejectedValue(new Error('fail'))
    renderDeckPageWithoutParam()
    expect(await screen.findByRole('alert')).not.toBe(null)
    expect(viewApi.getVocabDeck).toHaveBeenCalledWith('')
  })

  it('カードが無い場合は空の案内を表示する', async () => {
    vi.mocked(viewApi.getVocabDeck).mockResolvedValue(vocabDeckDetailFixture({ cards: [] }))
    renderDeckPage()
    expect(await screen.findByText('カードがありません')).not.toBe(null)
  })

  it('カードがあれば一覧とクイズへのリンクを表示する', async () => {
    vi.mocked(viewApi.getVocabDeck).mockResolvedValue(vocabDeckDetailFixture({ deck_name: '英単語' }))
    renderDeckPage()
    expect(await screen.findByText('英単語')).not.toBe(null)
    expect(screen.getByText('apple')).not.toBe(null)
    expect(
      screen.getByRole('link', { name: '復習クイズに挑戦する' }).getAttribute('href'),
    ).toBe('/vocab/1/quiz')
  })
})
