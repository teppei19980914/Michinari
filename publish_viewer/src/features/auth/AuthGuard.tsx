import type { ReactNode } from 'react'
import { Navigate } from 'react-router-dom'
import { useAuth } from './useAuth'
import { ROUTES } from '../../constants/routes'
import { t } from '../../locales/t'

/** 未ログインなら/loginへリダイレクトする（単位3、既存ローカルアプリには前例が無い新規実装）。
 * `status === 'loading'`の間（起動時の`GET /auth/session`応答待ち）は何も描画しない。 */
export function AuthGuard({ children }: { children: ReactNode }) {
  const { status } = useAuth()

  if (status === 'loading') {
    return (
      <p role="status" className="p-6 text-text-secondary">
        {t('common.loading')}
      </p>
    )
  }
  if (status === 'unauthenticated') {
    return <Navigate to={ROUTES.login()} replace />
  }
  return <>{children}</>
}
