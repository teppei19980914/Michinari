import { describe, expect, it } from 'vitest'
import { vocabCardFixture } from '../../test/fixtures'
import { buildEligibleItems, buildInstantQuiz, hasEnoughCardsForInstantQuiz } from './buildInstantQuiz'

const TERM_CARD = vocabCardFixture({ local_card_id: 1, card_type: 'TERM', term: 'apple', meaning: 'りんご' })
const SITUATION_CARD = vocabCardFixture({
  local_card_id: 2,
  card_type: 'SITUATION',
  term: '謝罪する',
  situation_text: '会議に遅刻した場面',
})

describe('buildEligibleItems', () => {
  it('TERMカードは用語→意味、SITUATIONカードは状況→用語で出題対象にする', () => {
    const items = buildEligibleItems([TERM_CARD, SITUATION_CARD])
    expect(items).toEqual([
      { cardId: 1, promptText: 'apple', answerText: 'りんご' },
      { cardId: 2, promptText: '会議に遅刻した場面', answerText: '謝罪する' },
    ])
  })

  it('意味の無いTERMカード・状況文の無いSITUATIONカードは除外する', () => {
    const brokenTerm = vocabCardFixture({ local_card_id: 3, card_type: 'TERM', meaning: '' })
    const brokenSituation = vocabCardFixture({
      local_card_id: 4,
      card_type: 'SITUATION',
      situation_text: null,
    })
    expect(buildEligibleItems([brokenTerm, brokenSituation])).toEqual([])
  })
})

describe('hasEnoughCardsForInstantQuiz', () => {
  it('出題対象が2件以上ならtrue', () => {
    expect(hasEnoughCardsForInstantQuiz([TERM_CARD, SITUATION_CARD])).toBe(true)
  })

  it('出題対象が1件以下ならfalse', () => {
    expect(hasEnoughCardsForInstantQuiz([TERM_CARD])).toBe(false)
    expect(hasEnoughCardsForInstantQuiz([])).toBe(false)
  })
})

describe('buildInstantQuiz', () => {
  it('指定件数ぶんの問題を生成し、各問題は正解を含む', () => {
    const cards = [
      TERM_CARD,
      SITUATION_CARD,
      vocabCardFixture({ local_card_id: 5, card_type: 'TERM', term: 'banana', meaning: 'バナナ' }),
    ]
    const questions = buildInstantQuiz(cards, 3)

    expect(questions).toHaveLength(3)
    for (const question of questions) {
      expect(question.correctIndex).toBeGreaterThanOrEqual(0)
      expect(question.choices[question.correctIndex]).toBeDefined()
      // 誤答に正解と同じ文字列は混ざらない（重複除去）。
      const others = question.choices.filter((_choice, index) => index !== question.correctIndex)
      expect(others).not.toContain(question.choices[question.correctIndex])
    }
  })

  it('同種の誤答候補が少ない場合は選択肢数が縮退する（最低2択）', () => {
    const questions = buildInstantQuiz([TERM_CARD, SITUATION_CARD], 2)
    for (const question of questions) {
      expect(question.choices).toHaveLength(2)
    }
  })

  it('出題数が出題可能数を超える場合は出題可能な分だけ返す', () => {
    const questions = buildInstantQuiz([TERM_CARD, SITUATION_CARD], 10)
    expect(questions).toHaveLength(2)
  })
})
