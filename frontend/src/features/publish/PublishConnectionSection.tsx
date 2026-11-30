import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { t } from '../../locales/t'
import { Card } from '../../components/Card'
import { Button } from '../../components/Button'
import { useToast } from '../../components/toastContext'
import {
  createPublishAccount,
  disconnectPublish,
  loginPublishAccount,
  type PublishConnectionRead,
} from '../../api/publish'
import { QUERY_KEYS } from '../../constants/queryKeys'
import { PublishConnectionForm } from './PublishConnectionForm'

/** Web公開機能（開発Todo_Web公開_v1.0 単位4）の接続設定。パスワードはこの画面の
 * 送信にしか使わず、ローカルには保存しない（D-19。保存されるAPIトークンは
 * バックエンドがDPAPIで暗号化したファイルに持つ、画面からは触れない）。 */
export function PublishConnectionSection({
  connection,
}: {
  connection: PublishConnectionRead
}) {
  const queryClient = useQueryClient()
  const { showToast, showApiError } = useToast()
  const [serverUrl, setServerUrl] = useState(connection.server_url)
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')

  const invalidateAfterConnectionChange = () => {
    queryClient.invalidateQueries({ queryKey: QUERY_KEYS.publishConnection() })
    queryClient.invalidateQueries({ queryKey: QUERY_KEYS.publishTargets() })
  }

  const onConnectionAttemptError = (error: unknown) => {
    // 失敗時もパスワードを画面状態に残さない（secret-reviewerレビュー、成功時と同様の扱い）。
    setPassword('')
    showApiError(error)
  }

  const createAccountMutation = useMutation({
    mutationFn: () => createPublishAccount(serverUrl, username, password),
    meta: { overlay: 'saving' },
    onSuccess: () => {
      setPassword('')
      invalidateAfterConnectionChange()
      showToast(t('publish.connection.connectSucceeded'))
    },
    onError: onConnectionAttemptError,
  })

  const loginMutation = useMutation({
    mutationFn: () => loginPublishAccount(serverUrl, username, password),
    meta: { overlay: 'saving' },
    onSuccess: () => {
      setPassword('')
      invalidateAfterConnectionChange()
      showToast(t('publish.connection.connectSucceeded'))
    },
    onError: onConnectionAttemptError,
  })

  const disconnectMutation = useMutation({
    mutationFn: disconnectPublish,
    meta: { overlay: 'saving' },
    onSuccess: () => {
      invalidateAfterConnectionChange()
      showToast(t('publish.connection.disconnectSucceeded'))
    },
    onError: showApiError,
  })

  const isSubmitting =
    createAccountMutation.isPending || loginMutation.isPending || disconnectMutation.isPending

  return (
    <Card className="flex flex-col gap-3">
      <h2 className="font-medium text-text-primary">{t('publish.connection.title')}</h2>
      {connection.connected ? (
        <>
          <p className="text-sm text-text-secondary">
            {t('publish.connection.connectedAs', {
              username: connection.username,
              serverUrl: connection.server_url,
            })}
          </p>
          <div className="flex justify-end">
            <Button
              type="button"
              variant="secondary"
              disabled={isSubmitting}
              onClick={() => {
                if (window.confirm(t('publish.connection.disconnectConfirm'))) {
                  disconnectMutation.mutate()
                }
              }}
            >
              {t('publish.connection.disconnectButton')}
            </Button>
          </div>
        </>
      ) : (
        <PublishConnectionForm
          serverUrl={serverUrl}
          onChangeServerUrl={setServerUrl}
          username={username}
          onChangeUsername={setUsername}
          password={password}
          onChangePassword={setPassword}
          isSubmitting={isSubmitting}
          onLogin={() => loginMutation.mutate()}
          onCreateAccount={() => createAccountMutation.mutate()}
        />
      )}
    </Card>
  )
}
