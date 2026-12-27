import { useState, type ReactNode } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { getVocabCardsWithStats, type VocabCardWithStats } from '../../api/view'
import { LoadingState } from '../../components/LoadingState'
import { ErrorState } from '../../components/ErrorState'
import { ROUTES } from '../../constants/routes'
import { t } from '../../locales/t'
import { useAuth } from '../auth/useAuth'
import type { VocabCardFilterKey, VocabCardTypeKey } from '../../constants/vocabQuiz'
import { InstantQuizSetupForm } from './InstantQuizSetupForm'
import { InstantQuizQuestionView } from './InstantQuizQuestionView'
import { QuizCompletedView } from './QuizCompletedView'
import { useInstantQuizSession } from './useInstantQuizSession'
import { buildEligibleItems } from './buildInstantQuiz'

/** 復習クイズ画面（開発Todo_Web版問題集・ガント充実_v1.0、単位D）。
 * `GET /view/vocab/{deckId}/cards-with-stats`で絞り込み済みのカードを取得し、その場で
 * 選択式の問題を組み立てる（`buildInstantQuiz.ts`のロジックは流用、入力が絞り込み済み
 * カードに変わるだけ）。出題セッションの状態管理は`useInstantQuizSession`に分離する。 */
export function PublishQuizPage() {
  const { deckId } = useParams<{ deckId: string }>()
  const { csrfToken } = useAuth()
  const [filter, setFilter] = useState<VocabCardFilterKey>('ALL')
  const [cardType, setCardType] = useState<VocabCardTypeKey>('ALL')
  const cardsQuery = useQuery({
    queryKey: ['vocab-cards-with-stats', deckId, filter, cardType],
    queryFn: () => getVocabCardsWithStats(deckId ?? '', { filter, cardType }),
  })

  const backLink = deckId && (
    <Link to={ROUTES.vocabDeck(deckId)} className="text-sm text-accent underline">
      {t('quiz.backToDeckLink')}
    </Link>
  )

  if (cardsQuery.isError) {
    return (
      <div className="flex flex-col gap-4">
        {backLink}
        <ErrorState error={cardsQuery.error} onRetry={() => cardsQuery.refetch()} />
      </div>
    )
  }
  if (!cardsQuery.data) {
    return (
      <div className="flex flex-col gap-4">
        {backLink}
        <LoadingState />
      </div>
    )
  }

  return (
    <PublishQuizSession
      backLink={backLink}
      cards={cardsQuery.data.cards}
      deckId={deckId}
      csrfToken={csrfToken}
      filter={filter}
      cardType={cardType}
      onFilterChange={setFilter}
      onCardTypeChange={setCardType}
    />
  )
}

function PublishQuizSession({
  backLink,
  cards,
  deckId,
  csrfToken,
  filter,
  cardType,
  onFilterChange,
  onCardTypeChange,
}: {
  backLink: ReactNode
  cards: VocabCardWithStats[]
  deckId: string | undefined
  csrfToken: string | null
  filter: VocabCardFilterKey
  cardType: VocabCardTypeKey
  onFilterChange: (filter: VocabCardFilterKey) => void
  onCardTypeChange: (cardType: VocabCardTypeKey) => void
}) {
  const session = useInstantQuizSession(cards, deckId, csrfToken)
  const eligibleCount = buildEligibleItems(cards).length

  if (session.questions === null) {
    return (
      <div className="flex flex-col gap-4">
        {backLink}
        <InstantQuizSetupForm
          key={`${filter}-${cardType}`}
          maxQuestionCount={eligibleCount}
          insufficientCards={eligibleCount < 2}
          filter={filter}
          cardType={cardType}
          onFilterChange={onFilterChange}
          onCardTypeChange={onCardTypeChange}
          onStart={session.start}
        />
      </div>
    )
  }

  if (session.index >= session.questions.length) {
    return (
      <div className="flex flex-col gap-4">
        {backLink}
        <QuizCompletedView
          correctCount={session.correctCount}
          total={session.questions.length}
          onRestart={session.restart}
        />
      </div>
    )
  }

  const question = session.questions[session.index]

  return (
    <div className="flex flex-col gap-4">
      {backLink}
      <InstantQuizQuestionView
        question={question}
        current={session.index + 1}
        total={session.questions.length}
        selectedIndex={session.selectedIndex}
        cardStats={session.currentCardStats}
        onChoiceClick={(choiceIndex) => session.answer(question, choiceIndex)}
        onNext={session.next}
      />
    </div>
  )
}
