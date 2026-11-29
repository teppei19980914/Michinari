import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { getVocabDeck } from '../../api/view'
import { LoadingState } from '../../components/LoadingState'
import { ErrorState } from '../../components/ErrorState'
import { ROUTES } from '../../constants/routes'
import { t } from '../../locales/t'
import { PublishVocabCardRow } from './PublishVocabCardRow'

/** 単語帳デッキの閲覧画面（単位3、D-06 閲覧専用）。カード一覧の表示と、復習クイズ画面への
 * 導線を持つ。 */
export function PublishVocabDeckPage() {
  const { deckId } = useParams<{ deckId: string }>()
  const deckQuery = useQuery({
    queryKey: ['vocab-deck', deckId],
    queryFn: () => getVocabDeck(deckId ?? ''),
  })

  const backLink = (
    <Link to={ROUTES.list()} className="text-sm text-accent underline">
      {t('vocab.backLink')}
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

  const deck = deckQuery.data

  return (
    <div className="flex flex-col gap-4">
      {backLink}
      <div className="flex items-center justify-between gap-2">
        <h1 className="text-lg font-semibold text-text-primary">{deck.deck_name}</h1>
        <span className="text-xs text-text-muted">{t('vocab.cardCount', { count: deck.cards.length })}</span>
      </div>
      {deckId && (
        <Link
          to={ROUTES.vocabQuiz(deckId)}
          className="self-start rounded bg-accent px-4 py-2 text-sm text-white"
        >
          {t('vocab.startQuizButton')}
        </Link>
      )}
      {deck.cards.length === 0 ? (
        <p className="text-sm text-text-muted">{t('vocab.emptyCards')}</p>
      ) : (
        <ul className="flex flex-col">
          {deck.cards.map((card) => (
            <PublishVocabCardRow key={card.local_card_id} card={card} />
          ))}
        </ul>
      )}
    </div>
  )
}
