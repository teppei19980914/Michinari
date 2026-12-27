import { t } from '../../locales/t'
import { QuizChoiceButton } from './QuizChoiceButton'
import type { InstantQuizQuestion } from './buildInstantQuiz'

/** 1問分の表示＋回答（`PublishQuizPage`から複雑度対策で分離した、CODING_RULES.md「保守性」）。
 * 事前アップロード済みのAI問題とは異なり解説が無いため、正誤ラベルのみを表示する。 */
export function InstantQuizQuestionView({
  question,
  current,
  total,
  selectedIndex,
  cardStats,
  onChoiceClick,
  onNext,
}: {
  question: InstantQuizQuestion
  current: number
  total: number
  selectedIndex: number | null
  cardStats: { answeredCount: number; correctCount: number } | null
  onChoiceClick: (choiceIndex: number) => void
  onNext: () => void
}) {
  const isAnswered = selectedIndex !== null
  const isCorrect = selectedIndex === question.correctIndex

  return (
    <>
      <p className="text-xs text-text-muted">{t('quiz.progressLabel', { current, total })}</p>
      <p className="text-base text-text-primary">{question.promptText}</p>
      <div className="flex flex-col gap-2">
        {question.choices.map((choice, choiceIndex) => (
          <QuizChoiceButton
            key={choiceIndex}
            label={choice}
            disabled={isAnswered}
            isSelected={selectedIndex === choiceIndex}
            isCorrectChoice={isAnswered && question.correctIndex === choiceIndex}
            onClick={() => onChoiceClick(choiceIndex)}
          />
        ))}
      </div>
      {isAnswered && (
        <div className="flex flex-col gap-2 rounded border border-border p-3">
          <p className="font-semibold text-text-primary">
            {isCorrect ? t('quiz.correctLabel') : t('quiz.incorrectLabel')}
          </p>
          {cardStats && (
            <p className="text-xs text-text-muted">
              {t('quiz.cardStatsLabel', {
                correct: cardStats.correctCount,
                answered: cardStats.answeredCount,
              })}
            </p>
          )}
          <button
            type="button"
            onClick={onNext}
            className="self-start rounded bg-accent px-4 py-2 text-sm text-white"
          >
            {t('quiz.nextButton')}
          </button>
        </div>
      )}
    </>
  )
}
