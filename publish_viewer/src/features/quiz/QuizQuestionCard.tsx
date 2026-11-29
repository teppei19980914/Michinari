import type { QuizQuestionPreview } from '../../api/view'
import type { QuizAnswerResult } from '../../api/quizAnswer'
import { t } from '../../locales/t'
import { QuizChoiceButton } from './QuizChoiceButton'

/** 問題文＋4択の表示（`PublishQuizPage`から複雑度対策で分離した、CODING_RULES.md「保守性」）。 */
export function QuizQuestionCard({
  question,
  selectedIndex,
  result,
  onChoiceClick,
}: {
  question: QuizQuestionPreview
  selectedIndex: number | null
  result: QuizAnswerResult | null
  onChoiceClick: (choiceIndex: number) => void
}) {
  const choices = [question.choice_1, question.choice_2, question.choice_3, question.choice_4]

  return (
    <>
      <p className="text-base text-text-primary">{question.question_text}</p>
      <p className="text-sm text-text-secondary">
        {t('quiz.answerStatsLabel', {
          answeredCount: question.answered_count,
          correctCount: question.correct_count,
        })}
      </p>
      <div className="flex flex-col gap-2">
        {choices.map((choice, choiceIndex) => (
          <QuizChoiceButton
            key={choiceIndex}
            label={choice}
            disabled={result !== null}
            isSelected={selectedIndex === choiceIndex}
            isCorrectChoice={result !== null && result.correct_choice_index === choiceIndex}
            onClick={() => onChoiceClick(choiceIndex)}
          />
        ))}
      </div>
    </>
  )
}
