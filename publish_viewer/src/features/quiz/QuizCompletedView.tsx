import { t } from '../../locales/t'

/** 全問終了後の結果表示（`PublishQuizPage`から複雑度対策で分離、CODING_RULES.md「保守性」）。 */
export function QuizCompletedView({
  correctCount,
  total,
  onRestart,
}: {
  correctCount: number
  total: number
  onRestart: () => void
}) {
  return (
    <>
      <p className="text-sm text-text-primary">{t('quiz.completedHeading')}</p>
      <p className="text-sm text-text-secondary">
        {t('quiz.scoreSummary', { correct: correctCount, total })}
      </p>
      <button
        type="button"
        onClick={onRestart}
        className="self-start rounded bg-accent px-4 py-2 text-sm text-white"
      >
        {t('quiz.restartButton')}
      </button>
    </>
  )
}
