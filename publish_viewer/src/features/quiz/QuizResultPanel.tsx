import type { QuizAnswerResult } from '../../api/quizAnswer'
import { t } from '../../locales/t'

/** 回答結果（正誤・解説・次へボタン）。`PublishQuizPage`から複雑度対策で分離した
 * （CODING_RULES.md「保守性」）。 */
export function QuizResultPanel({ result, onNext }: { result: QuizAnswerResult; onNext: () => void }) {
  return (
    <div className="flex flex-col gap-2 rounded border border-border p-3">
      <p className="font-semibold text-text-primary">
        {result.is_correct ? t('quiz.correctLabel') : t('quiz.incorrectLabel')}
      </p>
      <p className="text-sm font-semibold text-text-secondary">{t('quiz.explanationHeading')}</p>
      <p className="text-sm text-text-secondary">{result.explanation}</p>
      <button
        type="button"
        onClick={onNext}
        className="self-start rounded bg-accent px-4 py-2 text-sm text-white"
      >
        {t('quiz.nextButton')}
      </button>
    </div>
  )
}
