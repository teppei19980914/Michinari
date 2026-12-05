import { describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route, Routes } from 'react-router-dom'
import { PublishQuizPage } from './PublishQuizPage'
import { renderWithProviders } from '../../test/renderWithProviders'
import { vocabCardFixture, vocabDeckDetailFixture } from '../../test/fixtures'
import * as viewApi from '../../api/view'

vi.mock('../../api/view')

const CARD_APPLE = vocabCardFixture({ local_card_id: 1, term: 'apple', meaning: 'りんご' })
const CARD_BANANA = vocabCardFixture({ local_card_id: 2, term: 'banana', meaning: 'バナナ' })

/** 問題文（term）からその問題の正解（meaning）を引く（出題はシャッフルされるため、
 * どちらのカードが先に出ても対応できるようにする）。 */
function correctAnswerFor(promptText: string): string {
  return promptText === CARD_APPLE.term ? CARD_APPLE.meaning : CARD_BANANA.meaning
}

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

async function startQuiz() {
  await userEvent.click(await screen.findByRole('button', { name: '出題をはじめる' }))
}

describe('PublishQuizPage', () => {
  it('URLにdeckIdが無い場合も空文字で取得を試み、戻るリンクを出さない（防御的分岐）', async () => {
    vi.mocked(viewApi.getVocabDeck).mockRejectedValue(new Error('fail'))
    renderQuizPageWithoutParam()
    expect(await screen.findByRole('alert')).not.toBe(null)
    expect(viewApi.getVocabDeck).toHaveBeenCalledWith('')
    expect(screen.queryByText('単語帳に戻る')).toBe(null)
  })

  it('取得失敗時はエラー表示を出し、再試行で再取得する', async () => {
    vi.mocked(viewApi.getVocabDeck).mockRejectedValue(new Error('fail'))
    renderQuizPage()
    expect(await screen.findByRole('alert')).not.toBe(null)
    const callsBefore = vi.mocked(viewApi.getVocabDeck).mock.calls.length
    await userEvent.click(screen.getByRole('button', { name: '再試行' }))
    expect(vi.mocked(viewApi.getVocabDeck).mock.calls.length).toBeGreaterThan(callsBefore)
  })

  it('読み込み中はローディングを表示する', () => {
    vi.mocked(viewApi.getVocabDeck).mockReturnValue(new Promise(() => {}))
    renderQuizPage()
    expect(screen.getByRole('status')).not.toBe(null)
  })

  it('出題可能なカードが2枚未満の場合は案内を表示する', async () => {
    vi.mocked(viewApi.getVocabDeck).mockResolvedValue(
      vocabDeckDetailFixture({ cards: [CARD_APPLE] }),
    )
    renderQuizPage()
    expect(await screen.findByText('出題できるカードが足りません')).not.toBe(null)
  })

  it('意味の無いTERMカード・状況文の無いSITUATIONカードは出題対象から除外する', async () => {
    const brokenTerm = vocabCardFixture({ local_card_id: 3, card_type: 'TERM', meaning: '' })
    const brokenSituation = vocabCardFixture({
      local_card_id: 4,
      card_type: 'SITUATION',
      situation_text: null,
    })
    vi.mocked(viewApi.getVocabDeck).mockResolvedValue(
      vocabDeckDetailFixture({ cards: [CARD_APPLE, brokenTerm, brokenSituation] }),
    )
    renderQuizPage()
    expect(await screen.findByText('出題できるカードが足りません')).not.toBe(null)
  })

  it('出題数を変更してから開始すると、変更後の件数ぶん出題される', async () => {
    vi.mocked(viewApi.getVocabDeck).mockResolvedValue(
      vocabDeckDetailFixture({ cards: [CARD_APPLE, CARD_BANANA] }),
    )
    renderQuizPage()

    const countInput = await screen.findByLabelText('出題数')
    await userEvent.clear(countInput)
    await userEvent.type(countInput, '1')
    await startQuiz()

    await screen.findByText(/apple|banana/)
    const prompt = (await screen.findByText(/apple|banana/)).textContent ?? ''
    await userEvent.click(screen.getByRole('button', { name: correctAnswerFor(prompt) }))
    await userEvent.click(await screen.findByRole('button', { name: '次の問題へ' }))

    expect(await screen.findByText('すべての問題に回答しました')).not.toBe(null)
    expect(screen.getByText('1 / 1 正解')).not.toBe(null)
  })

  it('出題を開始すると問題が表示され、正解を選ぶと正解表示になる', async () => {
    vi.mocked(viewApi.getVocabDeck).mockResolvedValue(
      vocabDeckDetailFixture({ cards: [CARD_APPLE, CARD_BANANA] }),
    )
    renderQuizPage()

    expect(await screen.findByText('出題数')).not.toBe(null)
    await startQuiz()

    const prompt = (await screen.findByText(/apple|banana/)).textContent ?? ''
    await userEvent.click(screen.getByRole('button', { name: correctAnswerFor(prompt) }))

    expect(await screen.findByText('正解')).not.toBe(null)
  })

  it('不正解を選ぶと不正解表示になる', async () => {
    vi.mocked(viewApi.getVocabDeck).mockResolvedValue(
      vocabDeckDetailFixture({ cards: [CARD_APPLE, CARD_BANANA] }),
    )
    renderQuizPage()
    await startQuiz()

    const prompt = (await screen.findByText(/apple|banana/)).textContent ?? ''
    const correct = correctAnswerFor(prompt)
    const wrongLabel = correct === CARD_APPLE.meaning ? CARD_BANANA.meaning : CARD_APPLE.meaning
    await userEvent.click(screen.getByRole('button', { name: wrongLabel }))

    expect(await screen.findByText('不正解')).not.toBe(null)
  })

  it('選んだ後は選択肢が無効化され、同じ問題への再クリックを受け付けない（防御的分岐）', async () => {
    vi.mocked(viewApi.getVocabDeck).mockResolvedValue(
      vocabDeckDetailFixture({ cards: [CARD_APPLE, CARD_BANANA] }),
    )
    renderQuizPage()
    await startQuiz()

    const prompt = (await screen.findByText(/apple|banana/)).textContent ?? ''
    const correct = correctAnswerFor(prompt)
    await userEvent.click(screen.getByRole('button', { name: correct }))
    expect(await screen.findByText('正解')).not.toBe(null)

    const wrongLabel = correct === CARD_APPLE.meaning ? CARD_BANANA.meaning : CARD_APPLE.meaning
    const wrongButton = screen.getByRole('button', { name: wrongLabel }) as HTMLButtonElement
    expect(wrongButton.disabled).toBe(true)
  })

  it('全問終了すると正答数と完了表示を出し、もう一度挑戦すると出題設定に戻る', async () => {
    vi.mocked(viewApi.getVocabDeck).mockResolvedValue(
      vocabDeckDetailFixture({ cards: [CARD_APPLE, CARD_BANANA] }),
    )
    renderQuizPage()
    await startQuiz()

    for (let i = 0; i < 2; i += 1) {
      const prompt = (await screen.findByText(/apple|banana/)).textContent ?? ''
      await userEvent.click(screen.getByRole('button', { name: correctAnswerFor(prompt) }))
      await userEvent.click(await screen.findByRole('button', { name: '次の問題へ' }))
    }

    expect(await screen.findByText('すべての問題に回答しました')).not.toBe(null)
    expect(screen.getByText('2 / 2 正解')).not.toBe(null)

    await userEvent.click(screen.getByRole('button', { name: 'もう一度挑戦する' }))
    expect(await screen.findByText('出題数')).not.toBe(null)
  })
})
