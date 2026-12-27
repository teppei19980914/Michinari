import { useState } from 'react'
import { answerVocabCard, type VocabCardWithStats } from '../../api/view'
import { buildInstantQuiz, type InstantQuizQuestion } from './buildInstantQuiz'

export type CardAnswerStats = { answeredCount: number; correctCount: number }

/** 回答記録API呼び出し（同期失敗は出題の進行を妨げない、結果はローカル版への片方向同期の
 * 付加情報のため、呼び出し元では結果の有無のみ扱う）。 */
async function recordVocabCardAnswer(
  deckId: string,
  csrfToken: string,
  cardId: number,
  choiceIndex: number,
  isCorrect: boolean,
): Promise<CardAnswerStats | null> {
  try {
    const result = await answerVocabCard(
      deckId,
      cardId,
      { chosen_index: choiceIndex, is_correct: isCorrect, client_answer_uuid: crypto.randomUUID() },
      csrfToken,
    )
    return { answeredCount: result.answered_count, correctCount: result.correct_count }
  } catch {
    return null
  }
}

/** 即時出題セッションの状態管理（`PublishQuizPage`から複雑度対策で分離、CODING_RULES.md
 * 「保守性」。ローカルの`useVocabQuizSession`と同じ考え方）。回答確定時に`answer()`が
 * `POST .../answer`を呼び、応答の正誤件数を`currentCardStats`へ反映する
 * （D-7：Webで解いた結果はローカル版のワードノート成績へ片方向で同期される）。 */
export function useInstantQuizSession(
  cards: VocabCardWithStats[],
  deckId: string | undefined,
  csrfToken: string | null,
) {
  const [questions, setQuestions] = useState<InstantQuizQuestion[] | null>(null)
  const [index, setIndex] = useState(0)
  const [selectedIndex, setSelectedIndex] = useState<number | null>(null)
  const [correctCount, setCorrectCount] = useState(0)
  const [currentCardStats, setCurrentCardStats] = useState<CardAnswerStats | null>(null)

  function start(questionCount: number) {
    setQuestions(buildInstantQuiz(cards, questionCount))
    setIndex(0)
    setSelectedIndex(null)
    setCorrectCount(0)
    setCurrentCardStats(null)
  }

  function answer(question: InstantQuizQuestion, choiceIndex: number) {
    /* v8 ignore next: 回答後は選択肢ボタンがdisabledになり、disabled要素はクリックイベント
     * 自体を発火しない（ブラウザ・jsdomいずれも同様）ため、UI操作からは到達しない防御的分岐
     * （`PublishQuizPage.tsx`旧実装・2026-12-03のdocstringと同じ判断）。 */
    if (selectedIndex !== null) return
    const isCorrect = choiceIndex === question.correctIndex
    setSelectedIndex(choiceIndex)
    if (isCorrect) {
      setCorrectCount((current) => current + 1)
    }
    if (!deckId || !csrfToken) return
    recordVocabCardAnswer(deckId, csrfToken, question.cardId, choiceIndex, isCorrect).then((stats) => {
      if (stats) setCurrentCardStats(stats)
    })
  }

  function next() {
    setSelectedIndex(null)
    setCurrentCardStats(null)
    setIndex((current) => current + 1)
  }

  function restart() {
    setQuestions(null)
  }

  return { questions, index, selectedIndex, correctCount, currentCardStats, start, answer, next, restart }
}
