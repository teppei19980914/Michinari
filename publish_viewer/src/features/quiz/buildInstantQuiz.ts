import type { VocabCard } from '../../api/view'

/** 即時出題の1問分（公開済み単語データのみから、その場で生成する。単位6拡張：
 * 事前アップロード済みAI問題〈`published_quiz_question`〉への依存をやめ、
 * `PublishVocabDeckPage`と同じ`GET /view/vocab/{deckId}`の応答だけで完結させる）。 */
export type InstantQuizQuestion = {
  cardId: number
  promptText: string
  choices: string[]
  correctIndex: number
}

type EligibleItem = {
  cardId: number
  promptText: string
  answerText: string
}

const MAX_CHOICES = 4

function shuffle<T>(items: T[]): T[] {
  const result = [...items]
  for (let i = result.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[result[i], result[j]] = [result[j], result[i]]
  }
  return result
}

/** TERMカードは「用語→意味」、それ以外（SITUATION）は「状況→用語」で出題する
 * （既存`PublishVocabCardRow`の表示分岐と同じ対応）。値が欠けているカードは
 * 出題対象から除外する（防御的分岐、スキーマ上は必須だが公開データを信用しすぎない）。 */
function toEligibleItem(card: VocabCard): EligibleItem | null {
  if (card.card_type === 'TERM') {
    return card.meaning
      ? { cardId: card.local_card_id, promptText: card.term, answerText: card.meaning }
      : null
  }
  return card.situation_text
    ? { cardId: card.local_card_id, promptText: card.situation_text, answerText: card.term }
    : null
}

export function buildEligibleItems(cards: VocabCard[]): EligibleItem[] {
  return cards.map(toEligibleItem).filter((item): item is EligibleItem => item !== null)
}

/** 出題可能数（選択肢を1問でも作れる最小単位）。2件未満だと誤答の選択肢を
 * 1つも用意できないため出題不可とする。 */
export function hasEnoughCardsForInstantQuiz(cards: VocabCard[]): boolean {
  return buildEligibleItems(cards).length >= 2
}

/** カード配列から即時出題分の問題を生成する。誤答はデッキ内の他カードの正解候補から
 * ランダムに最大3件抽出する（同種カードが少ない場合は選択肢数が自然に縮退する）。 */
export function buildInstantQuiz(cards: VocabCard[], questionCount: number): InstantQuizQuestion[] {
  const eligible = buildEligibleItems(cards)
  const allAnswers = eligible.map((item) => item.answerText)
  const selected = shuffle(eligible).slice(0, Math.max(0, questionCount))

  return selected.map((item) => {
    const distractorPool = shuffle(
      Array.from(new Set(allAnswers.filter((answer) => answer !== item.answerText))),
    ).slice(0, MAX_CHOICES - 1)
    const choices = shuffle([item.answerText, ...distractorPool])
    return {
      cardId: item.cardId,
      promptText: item.promptText,
      choices,
      correctIndex: choices.indexOf(item.answerText),
    }
  })
}
