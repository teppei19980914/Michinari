import { useState } from 'react'
import { t } from '../../locales/t'
import { VOCAB_CARD_FILTER_KEYS, VOCAB_CARD_TYPE_KEYS } from '../../constants/vocabQuiz'
import type { VocabCardFilterKey, VocabCardTypeKey } from '../../constants/vocabQuiz'

/** 即時出題の開始フォーム（カード種別・絞り込み・問題数。開発Todo_Web版問題集・
 * ガント充実_v1.0 4章）。出題形式・並び順はD-9によりスコープ外（選択式・ランダム固定）
 * のため、ローカルの`VocabQuizSetupForm`と異なり持たない。絞り込み条件が変わるたびに
 * `PublishQuizPage`側で出題可能なカード一覧を取得し直すため、`filter`/`cardType`は
 * 制御コンポーネントとして親から受け取る。 */
export function InstantQuizSetupForm({
  maxQuestionCount,
  insufficientCards,
  filter,
  cardType,
  onFilterChange,
  onCardTypeChange,
  onStart,
}: {
  maxQuestionCount: number
  insufficientCards: boolean
  filter: VocabCardFilterKey
  cardType: VocabCardTypeKey
  onFilterChange: (filter: VocabCardFilterKey) => void
  onCardTypeChange: (cardType: VocabCardTypeKey) => void
  onStart: (questionCount: number) => void
}) {
  const defaultCount = Math.min(10, Math.max(1, maxQuestionCount))
  const [questionCount, setQuestionCount] = useState(defaultCount)

  return (
    <div className="flex flex-col gap-3 rounded border border-border p-3">
      <label className="flex flex-col gap-1 text-sm text-text-secondary">
        {t('quiz.cardTypeFilterLabel')}
        <select
          value={cardType}
          onChange={(e) => onCardTypeChange(e.target.value as VocabCardTypeKey)}
          className="rounded border border-border-strong px-3 py-2 text-sm"
        >
          {VOCAB_CARD_TYPE_KEYS.map((key) => (
            <option key={key} value={key}>
              {t(`quiz.cardTypeOptions.${key}`)}
            </option>
          ))}
        </select>
      </label>

      <label className="flex flex-col gap-1 text-sm text-text-secondary">
        {t('quiz.filterLabel')}
        <select
          value={filter}
          onChange={(e) => onFilterChange(e.target.value as VocabCardFilterKey)}
          className="rounded border border-border-strong px-3 py-2 text-sm"
        >
          {VOCAB_CARD_FILTER_KEYS.map((key) => (
            <option key={key} value={key}>
              {t(`quiz.filterOptions.${key}`)}
            </option>
          ))}
        </select>
      </label>

      {insufficientCards ? (
        <p className="text-sm text-text-muted">{t('quiz.notEnoughCards')}</p>
      ) : (
        <>
          <label className="flex flex-col gap-1 text-sm text-text-secondary">
            {t('quiz.questionCountLabel')}
            <input
              type="number"
              min={1}
              max={maxQuestionCount}
              value={questionCount}
              onChange={(e) => setQuestionCount(Number(e.target.value))}
              className="rounded border border-border-strong px-3 py-2 text-sm"
            />
          </label>

          <p className="text-xs text-text-muted">{t('quiz.syncNotice')}</p>

          <button
            type="button"
            onClick={() => onStart(Math.min(Math.max(1, questionCount), maxQuestionCount))}
            className="self-start rounded bg-accent px-4 py-2 text-sm text-white"
          >
            {t('quiz.startButton')}
          </button>
        </>
      )}
    </div>
  )
}
