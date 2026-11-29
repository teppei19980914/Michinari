import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { listQuizQuestions } from '../../api/view'
import { answerQuizQuestion, type QuizAnswerResult } from '../../api/quizAnswer'
import { useAuth } from '../auth/useAuth'
import { LoadingState } from '../../components/LoadingState'
import { ErrorState } from '../../components/ErrorState'
import { ROUTES } from '../../constants/routes'
import { t } from '../../locales/t'
import { QuizQuestionCard } from './QuizQuestionCard'
import { QuizResultPanel } from './QuizResultPanel'

/** 復習クイズの回答画面（単位3、D-07・D-08）。既存`QuizSession.tsx`と同じ設計パターン
 * （question固定＋resultの2-state）だが、APIの型がpublish_server専用のため直接のimportは
 * せず、新規に実装する。`client_answer_uuid`はクライアント側で`crypto.randomUUID()`により
 * 生成する（STRIDE分析5章、回答の冪等性）。 */
export function PublishQuizPage() {
  const { deckId } = useParams<{ deckId: string }>()
  const { csrfToken } = useAuth()
  const questionsQuery = useQuery({
    queryKey: ['quiz-questions', deckId],
    queryFn: () => listQuizQuestions(deckId ?? ''),
  })
  const [index, setIndex] = useState(0)
  const [selectedIndex, setSelectedIndex] = useState<number | null>(null)
  const [result, setResult] = useState<QuizAnswerResult | null>(null)

  const answerMutation = useMutation({
    mutationFn: ({ questionId, chosenIndex }: { questionId: number; chosenIndex: number }) =>
      answerQuizQuestion(questionId, chosenIndex, crypto.randomUUID(), csrfToken ?? ''),
    onSuccess: (data) => setResult(data),
  })

  const backLink = deckId && (
    <Link to={ROUTES.vocabDeck(deckId)} className="text-sm text-accent underline">
      {t('quiz.backToDeckLink')}
    </Link>
  )

  if (questionsQuery.isError) {
    return (
      <div className="flex flex-col gap-4">
        {backLink}
        <ErrorState error={questionsQuery.error} onRetry={() => questionsQuery.refetch()} />
      </div>
    )
  }
  if (!questionsQuery.data) {
    return (
      <div className="flex flex-col gap-4">
        {backLink}
        <LoadingState />
      </div>
    )
  }

  const questions = questionsQuery.data
  if (questions.length === 0) {
    return (
      <div className="flex flex-col gap-4">
        {backLink}
        <p className="text-sm text-text-muted">{t('quiz.noQuestions')}</p>
      </div>
    )
  }
  if (index >= questions.length) {
    return (
      <div className="flex flex-col gap-4">
        {backLink}
        <p className="text-sm text-text-primary">{t('quiz.completedHeading')}</p>
      </div>
    )
  }

  const question = questions[index]

  function handleChoiceClick(choiceIndex: number) {
    /* v8 ignore next: 回答後は選択肢ボタンがdisabledになり、disabled要素はクリックイベント
     * 自体を発火しない（ブラウザ・jsdomいずれも同様）ため、UI操作からは到達しない防御的分岐。 */
    if (result !== null) return
    setSelectedIndex(choiceIndex)
    answerMutation.mutate({ questionId: question.id, chosenIndex: choiceIndex })
  }

  function handleNext() {
    setResult(null)
    setSelectedIndex(null)
    setIndex((current) => current + 1)
  }

  return (
    <div className="flex flex-col gap-4">
      {backLink}
      <p className="text-xs text-text-muted">
        {t('quiz.progressLabel', { current: index + 1, total: questions.length })}
      </p>
      <QuizQuestionCard
        question={question}
        selectedIndex={selectedIndex}
        result={result}
        onChoiceClick={handleChoiceClick}
      />
      {answerMutation.isError && (
        <ErrorState
          error={answerMutation.error}
          onRetry={() =>
            selectedIndex !== null &&
            answerMutation.mutate({ questionId: question.id, chosenIndex: selectedIndex })
          }
        />
      )}
      {result && <QuizResultPanel result={result} onNext={handleNext} />}
    </div>
  )
}
