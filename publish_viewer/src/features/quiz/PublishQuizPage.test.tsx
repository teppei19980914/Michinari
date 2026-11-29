import { describe, expect, it, vi } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route, Routes } from 'react-router-dom'
import { PublishQuizPage } from './PublishQuizPage'
import { renderWithProviders } from '../../test/renderWithProviders'
import { quizAnswerResultFixture, quizQuestionPreviewFixture } from '../../test/fixtures'
import * as viewApi from '../../api/view'
import * as quizAnswerApi from '../../api/quizAnswer'

vi.mock('../../api/view')
vi.mock('../../api/quizAnswer')

function renderQuizPage() {
  return renderWithProviders(
    <Routes>
      <Route path="/vocab/:deckId/quiz" element={<PublishQuizPage />} />
    </Routes>,
    { initialEntries: ['/vocab/1/quiz'] },
  )
}

function renderQuizPageWithoutParam() {
  return renderWithProviders(
    <Routes>
      <Route path="/quiz-no-param" element={<PublishQuizPage />} />
    </Routes>,
    { initialEntries: ['/quiz-no-param'] },
  )
}

describe('PublishQuizPage', () => {
  it('URLにdeckIdが無い場合も空文字で取得を試み、戻るリンクを出さない（防御的分岐）', async () => {
    vi.mocked(viewApi.listQuizQuestions).mockRejectedValue(new Error('fail'))
    renderQuizPageWithoutParam()
    expect(await screen.findByRole('alert')).not.toBe(null)
    expect(viewApi.listQuizQuestions).toHaveBeenCalledWith('')
    expect(screen.queryByText('単語帳に戻る')).toBe(null)
  })

  it('csrfTokenが無い場合は空文字で回答を送信する（防御的分岐）', async () => {
    vi.mocked(viewApi.listQuizQuestions).mockResolvedValue([quizQuestionPreviewFixture()])
    vi.mocked(quizAnswerApi.answerQuizQuestion).mockResolvedValue(quizAnswerResultFixture())
    renderWithProviders(
      <Routes>
        <Route path="/vocab/:deckId/quiz" element={<PublishQuizPage />} />
      </Routes>,
      { initialEntries: ['/vocab/1/quiz'], auth: { csrfToken: null } },
    )

    await userEvent.click(await screen.findByRole('button', { name: 'りんご' }))

    expect(quizAnswerApi.answerQuizQuestion).toHaveBeenCalledWith(1, 0, expect.any(String), '')
  })

  it('取得失敗時はエラー表示を出し、再試行で再取得する', async () => {
    vi.mocked(viewApi.listQuizQuestions).mockRejectedValue(new Error('fail'))
    renderQuizPage()
    expect(await screen.findByRole('alert')).not.toBe(null)
    const callsBefore = vi.mocked(viewApi.listQuizQuestions).mock.calls.length
    await userEvent.click(screen.getByRole('button', { name: '再試行' }))
    expect(vi.mocked(viewApi.listQuizQuestions).mock.calls.length).toBeGreaterThan(callsBefore)
  })

  it('読み込み中はローディングを表示する', () => {
    vi.mocked(viewApi.listQuizQuestions).mockReturnValue(new Promise(() => {}))
    renderQuizPage()
    expect(screen.getByRole('status')).not.toBe(null)
  })

  it('問題が無い場合は案内を表示する', async () => {
    vi.mocked(viewApi.listQuizQuestions).mockResolvedValue([])
    renderQuizPage()
    expect(await screen.findByText('問題がありません')).not.toBe(null)
  })

  it('正誤件数の集計（ローカル解答実績のWeb同期）を表示する', async () => {
    vi.mocked(viewApi.listQuizQuestions).mockResolvedValue([
      quizQuestionPreviewFixture({ answered_count: 3, correct_count: 2 }),
    ])
    renderQuizPage()
    expect(await screen.findByText('解答済み 3 回・正解 2 回')).not.toBe(null)
  })

  it('正解を選ぶと正解表示・解説を表示し、次へ進むと完了表示になる', async () => {
    vi.mocked(viewApi.listQuizQuestions).mockResolvedValue([quizQuestionPreviewFixture()])
    vi.mocked(quizAnswerApi.answerQuizQuestion).mockResolvedValue(
      quizAnswerResultFixture({ is_correct: true, correct_choice_index: 0 }),
    )
    renderQuizPage()

    await userEvent.click(await screen.findByRole('button', { name: 'りんご' }))

    expect(await screen.findByText('正解')).not.toBe(null)
    expect(screen.getByText('appleはりんごです。')).not.toBe(null)
    expect(quizAnswerApi.answerQuizQuestion).toHaveBeenCalledWith(
      1,
      0,
      expect.any(String),
      'test-csrf-token',
    )

    await userEvent.click(screen.getByRole('button', { name: '次の問題へ' }))
    expect(await screen.findByText('すべての問題に回答しました')).not.toBe(null)
  })

  it('不正解を選ぶと不正解表示になる', async () => {
    vi.mocked(viewApi.listQuizQuestions).mockResolvedValue([quizQuestionPreviewFixture()])
    vi.mocked(quizAnswerApi.answerQuizQuestion).mockResolvedValue(
      quizAnswerResultFixture({ is_correct: false, correct_choice_index: 0 }),
    )
    renderQuizPage()

    await userEvent.click(await screen.findByRole('button', { name: 'バナナ' }))

    expect(await screen.findByText('不正解')).not.toBe(null)
  })

  it('回答送信に失敗した場合は再試行できる', async () => {
    vi.mocked(viewApi.listQuizQuestions).mockResolvedValue([quizQuestionPreviewFixture()])
    vi.mocked(quizAnswerApi.answerQuizQuestion)
      .mockRejectedValueOnce(new Error('network'))
      .mockResolvedValueOnce(quizAnswerResultFixture())
    renderQuizPage()

    await userEvent.click(await screen.findByRole('button', { name: 'りんご' }))
    await waitFor(() => expect(screen.getByRole('alert')).not.toBe(null))

    await userEvent.click(screen.getByRole('button', { name: '再試行' }))
    expect(await screen.findByText('正解')).not.toBe(null)
  })
})
