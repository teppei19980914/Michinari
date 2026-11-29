import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { ApiError, apiErrorMessage } from '../api/client'
import { useAuth } from '../features/auth/useAuth'
import { ROUTES } from '../constants/routes'
import { t } from '../locales/t'

/** セッション切れ・公開停止済み（404）・通信エラーの3状態をまとめて扱う（単位3必須要件）。
 * セッション切れ（401 SESSION_REQUIRED）はクライアント側の状態を破棄しログイン画面へ
 * リダイレクトする。それ以外（404・通信エラー等）はエラー文言と再試行ボタンを表示する。 */
export function ErrorState({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const { clearSession } = useAuth()
  const navigate = useNavigate()
  const isSessionExpired = error instanceof ApiError && error.code === 'SESSION_REQUIRED'

  useEffect(() => {
    if (isSessionExpired) {
      clearSession()
      navigate(ROUTES.login(), { replace: true })
    }
  }, [isSessionExpired, clearSession, navigate])

  if (isSessionExpired) {
    return null
  }

  return (
    <div role="alert" className="flex flex-col items-start gap-2 text-sm text-danger-text">
      <p>{apiErrorMessage(error)}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="rounded border border-border-strong px-3 py-1 text-text-secondary"
        >
          {t('common.retryButton')}
        </button>
      )}
    </div>
  )
}
