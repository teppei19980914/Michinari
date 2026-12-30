import { useQuery } from '@tanstack/react-query'
import { t } from '../../locales/t'
import { QUERY_KEYS } from '../../constants/queryKeys'
import { apiErrorMessage } from '../../api/client'
import { getPublishConnection, listPublishHistory, listPublishTargets } from '../../api/publish'
import { PublishConnectionSection } from '../publish/PublishConnectionSection'
import { PublishTargetsSection } from '../publish/PublishTargetsSection'
import { PublishHistorySection } from '../publish/PublishHistorySection'

/** Web公開設定（開発Todo_Web公開_v1.0 単位4）。接続・公開対象の選択/確認/公開・公開停止・
 * 「すべて同期」・履行履歴をまとめる。設定画面のアコーディオン1区画として表示する
 * （2026-12、設定画面の簡素化。専用ページ・専用ルートは廃止）。 */
export function PublishSettingsSection() {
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
    <div className="flex flex-col gap-4">
      <h2 className="text-lg font-semibold text-text-primary">{t('publish.title')}</h2>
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
