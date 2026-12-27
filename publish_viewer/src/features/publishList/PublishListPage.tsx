import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { listGanttSnapshots, listVocabDecks } from '../../api/view'
import { LoadingState } from '../../components/LoadingState'
import { ErrorState } from '../../components/ErrorState'
import { ROUTES } from '../../constants/routes'
import { t } from '../../locales/t'

/** 更新日時（ISO、`YYYY-MM-DDTHH:MM:SSZ`）の日付部分のみを表示用に取り出す（開発Todo_Web版
 * 問題集・ガント充実_v1.0 D-13）。公開対象名が重複する場合（同じ目標名で複数回公開した
 * ガントチャート等）に一覧上で見分ける手がかりとして添える。 */
function dateOnly(isoDateTime: string): string {
  return isoDateTime.slice(0, 10)
}

/** 公開物一覧画面（単位3、D-13でナビゲーション改善）。ログイン中のアカウントが公開中の
 * ガントチャート・単語帳を、種別ごとにセクション分けして一覧表示する（D-21、account_idで
 * 常にフィルタされたAPIを使う）。公開対象名が重複しうる前提で、各項目に更新日（・単語帳は
 * カード件数も）を添えて判別しやすくする。 */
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
              <li key={item.id} className="flex items-baseline gap-2">
                <Link to={ROUTES.gantt(item.id)} className="text-accent underline">
                  {item.goal_name}
                </Link>
                <span className="text-xs text-text-muted">
                  {t('list.updatedAtLabel', { date: dateOnly(item.updated_at) })}
                </span>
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
              <li key={deck.id} className="flex items-baseline gap-2">
                <Link to={ROUTES.vocabDeck(deck.id)} className="text-accent underline">
                  {deck.deck_name}
                </Link>
                <span className="text-xs text-text-muted">
                  {t('vocab.cardCount', { count: deck.card_count })}
                  {t('list.separator')}
                  {t('list.updatedAtLabel', { date: dateOnly(deck.updated_at) })}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
