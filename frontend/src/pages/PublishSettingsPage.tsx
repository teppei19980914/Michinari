import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { t } from '../locales/t'
import { ROUTES } from '../constants/routes'
import { QUERY_KEYS } from '../constants/queryKeys'
import { apiErrorMessage } from '../api/client'
import { getPublishConnection, listPublishHistory, listPublishTargets } from '../api/publish'
import { PublishConnectionSection } from '../features/publish/PublishConnectionSection'
import { PublishTargetsSection } from '../features/publish/PublishTargetsSection'
import { PublishHistorySection } from '../features/publish/PublishHistorySection'

/** Web公開設定（開発Todo_Web公開_v1.0 単位4）。接続・公開対象の選択/確認/公開・公開停止・
 * 「すべて同期」・履行履歴をまとめる。`SettingsPage`からリンクで遷移する
 * （データ管理・システム情報と同じ扱い、`GlobalNav`には出さない）。 */
export function PublishSettingsPage() {
  const connectionQuery = useQuery({
    queryKey: QUERY_KEYS.publishConnection(),
    queryFn: getPublishConnection,
  })
  const targetsQuery = useQuery({
    queryKey: QUERY_KEYS.publishTargets(),
    queryFn: listPublishTargets,
  })
  const historyQuery = useQuery({
    queryKey: QUERY_KEYS.publishHistory(),
    queryFn: listPublishHistory,
  })

  if (connectionQuery.isLoading || targetsQuery.isLoading || historyQuery.isLoading) {
    return <p className="p-6 text-sm text-text-faint">{t('common.loading')}</p>
  }
  if (
    connectionQuery.isError ||
    !connectionQuery.data ||
    targetsQuery.isError ||
    !targetsQuery.data ||
    historyQuery.isError ||
    !historyQuery.data
  ) {
    return (
      <p className="p-6 text-sm text-danger-text">
        {apiErrorMessage(connectionQuery.error ?? targetsQuery.error ?? historyQuery.error)}
      </p>
    )
  }

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-4 p-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold text-text-primary">{t('publish.title')}</h1>
        <Link to={ROUTES.settings} className="text-sm text-accent hover:underline">
          {t('publish.backToSettingsLink')}
        </Link>
      </div>
      <PublishConnectionSection connection={connectionQuery.data} />
      {connectionQuery.data.connected && (
        <>
          <PublishTargetsSection targets={targetsQuery.data} />
          <PublishHistorySection history={historyQuery.data} />
        </>
      )}
    </div>
  )
}
