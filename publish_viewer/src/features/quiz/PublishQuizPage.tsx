import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { getVocabDeck } from '../../api/view'
import { LoadingState } from '../../components/LoadingState'
import { ErrorState } from '../../components/ErrorState'
import { ROUTES } from '../../constants/routes'
import { t } from '../../locales/t'
import { QuizChoiceButton } from './QuizChoiceButton'
import { InstantQuizSetupForm } from './InstantQuizSetupForm'
import {
  buildEligibleItems,
  buildInstantQuiz,
  type InstantQuizQuestion,
} from './buildInstantQuiz'

/** 復習クイズ画面（単位6拡張）。事前アップロード済みのAI生成問題
 * （`published_quiz_question`）には依存せず、`PublishVocabDeckPage`と同じ
 * `GET /view/vocab/{deckId}`の応答（公開済み単語データ）だけでその場に問題を組み立てる。
 * 回答はこの画面のローカル状態のみで完結し、サーバへは送信しない（公開ビューアでは
 * 解答実績を記録しない設計へ変更、Context参照）。 */
export function PublishQuizPage() {
  const { deckId } = useParams<{ deckId: string }>()
  const deckQuery = useQuery({
    queryKey: ['vocab-deck', deckId],
    queryFn: () => getVocabDeck(deckId ?? ''),
  })
  const [questions, setQuestions] = useState<InstantQuizQuestion[] | null>(null)
  const [index, setIndex] = useState(0)
  const [selectedIndex, setSelectedIndex] = useState<number | null>(null)
  const [correctCount, setCorrectCount] = useState(0)

  const backLink = deckId && (
    <Link to={ROUTES.vocabDeck(deckId)} className="text-sm text-accent underline">
      {t('quiz.backToDeckLink')}
    </Link>
  )

  if (deckQuery.isError) {
    return (
      <div className="flex flex-col gap-4">
        {backLink}
        <ErrorState error={deckQuery.error} onRetry={() => deckQuery.refetch()} />
      </div>
    )
  }
  if (!deckQuery.data) {
    return (
      <div className="flex flex-col gap-4">
        {backLink}
        <LoadingState />
      </div>
    )
  }

  const cards = deckQuery.data.cards
  const eligibleCount = buildEligibleItems(cards).length

  function handleStart(questionCount: number) {
    setQuestions(buildInstantQuiz(cards, questionCount))
    setIndex(0)
    setSelectedIndex(null)
    setCorrectCount(0)
  }

  function handleRestart() {
    setQuestions(null)
  }

  if (eligibleCount < 2) {
    return (
      <div className="flex flex-col gap-4">
        {backLink}
        <p className="text-sm text-text-muted">{t('quiz.notEnoughCards')}</p>
      </div>
    )
  }

  if (questions === null) {
    return (
      <div className="flex flex-col gap-4">
        {backLink}
        <InstantQuizSetupForm maxQuestionCount={eligibleCount} onStart={handleStart} />
      </div>
    )
  }

  if (index >= questions.length) {
    return (
      <div className="flex flex-col gap-4">
        {backLink}
        <p className="text-sm text-text-primary">{t('quiz.completedHeading')}</p>
        <p className="text-sm text-text-secondary">
          {t('quiz.scoreSummary', { correct: correctCount, total: questions.length })}
        </p>
        <button
          type="button"
          onClick={handleRestart}
          className="self-start rounded bg-accent px-4 py-2 text-sm text-white"
        >
          {t('quiz.restartButton')}
        </button>
      </div>
    )
  }

  const question = questions[index]
  const isAnswered = selectedIndex !== null
  const isCorrect = selectedIndex === question.correctIndex

  function handleChoiceClick(choiceIndex: number) {
    if (isAnswered) return
    setSelectedIndex(choiceIndex)
    if (choiceIndex === question.correctIndex) {
      setCorrectCount((current) => current + 1)
    }
  }

  function handleNext() {
    setSelectedIndex(null)
    setIndex((current) => current + 1)
  }

  return (
    <div className="flex flex-col gap-4">
      {backLink}
      <p className="text-xs text-text-muted">
        {t('quiz.progressLabel', { current: index + 1, total: questions.length })}
      </p>
      <p className="text-base text-text-primary">{question.promptText}</p>
      <div className="flex flex-col gap-2">
        {question.choices.map((choice, choiceIndex) => (
          <QuizChoiceButton
            key={choiceIndex}
            label={choice}
            disabled={isAnswered}
            isSelected={selectedIndex === choiceIndex}
            isCorrectChoice={isAnswered && question.correctIndex === choiceIndex}
            onClick={() => handleChoiceClick(choiceIndex)}
          />
        ))}
      </div>
      {isAnswered && (
        <div className="flex flex-col gap-2 rounded border border-border p-3">
          <p className="font-semibold text-text-primary">
            {isCorrect ? t('quiz.correctLabel') : t('quiz.incorrectLabel')}
          </p>
          <button
            type="button"
            onClick={handleNext}
            className="self-start rounded bg-accent px-4 py-2 text-sm text-white"
          >
            {t('quiz.nextButton')}
          </button>
        </div>
      )}
    </div>
  )
}
