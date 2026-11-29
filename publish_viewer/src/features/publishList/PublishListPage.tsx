import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { listGanttSnapshots, listVocabDecks } from '../../api/view'
import { LoadingState } from '../../components/LoadingState'
import { ErrorState } from '../../components/ErrorState'
import { ROUTES } from '../../constants/routes'
import { t } from '../../locales/t'

/** 公開物一覧画面（単位3）。ログイン中のアカウントが公開中のガントチャート・単語帳を、
 * 種別ごとにセクション分けして一覧表示する（D-21、account_idで常にフィルタされたAPIを使う）。 */
export function PublishListPage() {
  const ganttQuery = useQuery({ queryKey: ['gantt-list'], queryFn: listGanttSnapshots })
  const vocabQuery = useQuery({ queryKey: ['vocab-list'], queryFn: listVocabDecks })

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-lg font-semibold text-text-primary">{t('list.heading')}</h1>
      <section className="flex flex-col gap-2">
        <h2 className="text-sm font-semibold text-text-secondary">{t('list.ganttHeading')}</h2>
        {ganttQuery.isError ? (
          <ErrorState error={ganttQuery.error} onRetry={() => ganttQuery.refetch()} />
        ) : !ganttQuery.data ? (
          <LoadingState />
        ) : ganttQuery.data.length === 0 ? (
          <p className="text-sm text-text-muted">{t('list.emptyGantt')}</p>
        ) : (
          <ul className="flex flex-col gap-1">
            {ganttQuery.data.map((item) => (
              <li key={item.id}>
                <Link to={ROUTES.gantt(item.id)} className="text-accent underline">
                  {item.goal_name}
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
      <section className="flex flex-col gap-2">
        <h2 className="text-sm font-semibold text-text-secondary">{t('list.vocabHeading')}</h2>
        {vocabQuery.isError ? (
          <ErrorState error={vocabQuery.error} onRetry={() => vocabQuery.refetch()} />
        ) : !vocabQuery.data ? (
          <LoadingState />
        ) : vocabQuery.data.length === 0 ? (
          <p className="text-sm text-text-muted">{t('list.emptyVocab')}</p>
        ) : (
          <ul className="flex flex-col gap-1">
            {vocabQuery.data.map((deck) => (
              <li key={deck.id}>
                <Link to={ROUTES.vocabDeck(deck.id)} className="text-accent underline">
                  {deck.deck_name}
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
