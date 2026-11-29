import type { ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../features/auth/useAuth'
import { ROUTES } from '../constants/routes'
import { t } from '../locales/t'

/** 公開ビューア全画面共通のヘッダー（タイトル＋ログアウト）。スマホ幅でも1行に収まる
 * よう最小限の要素のみとする（既存frontendにはレスポンシブ対応のナビ前例が無い、単位3で新規）。 */
export function Layout({ children }: { children: ReactNode }) {
  const { logout } = useAuth()
  const navigate = useNavigate()

  async function handleLogout() {
    await logout()
    navigate(ROUTES.login(), { replace: true })
  }

  return (
    <div className="min-h-screen bg-surface">
      <header className="flex items-center justify-between gap-2 border-b border-border px-4 py-3">
        <span className="truncate text-base font-semibold text-text-primary">{t('app.title')}</span>
        <button
          type="button"
          onClick={handleLogout}
          className="shrink-0 rounded border border-border-strong px-3 py-1.5 text-sm text-text-secondary"
        >
          {t('nav.logoutButton')}
        </button>
      </header>
      <main className="px-4 py-4">{children}</main>
    </div>
  )
}
