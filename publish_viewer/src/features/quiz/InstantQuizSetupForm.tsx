import { useState } from 'react'
import { t } from '../../locales/t'

/** 即時出題の開始フォーム（件数のみ。フィルタ・並び順・出題形式はローカルの
 * `VocabQuizSetupForm`と異なり持たない。既存の`app/vocab/useVocabQuizSession`相当の
 * 複雑さは公開ビューアには不要なため最小構成にする）。 */
export function InstantQuizSetupForm({
  maxQuestionCount,
  onStart,
}: {
  maxQuestionCount: number
  onStart: (questionCount: number) => void
}) {
  const defaultCount = Math.min(10, maxQuestionCount)
  const [questionCount, setQuestionCount] = useState(defaultCount)

  return (
    <div className="flex flex-col gap-3 rounded border border-border p-3">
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
      <button
        type="button"
        onClick={() => onStart(Math.min(Math.max(1, questionCount), maxQuestionCount))}
        className="self-start rounded bg-accent px-4 py-2 text-sm text-white"
      >
        {t('quiz.startButton')}
      </button>
    </div>
  )
}
