import { createContext, useContext } from 'react'
import type { Account } from '../../api/auth'

/** 認証状態（単位3）。CSRFトークン・アカウント情報はReactのstate（メモリ）にのみ保持し、
 * `localStorage`/`sessionStorage`には保存しない（CLAUDE.md「ブラウザ記憶領域への認証情報の
 * 保持禁止」）。実体（Provider）は`AuthContext.tsx`、ここはReact Fast Refreshの制約
 * （1ファイル=コンポーネントのみ）のためContext定義とhookのみを置く。 */
export type AuthStatus = 'loading' | 'authenticated' | 'unauthenticated'

export type AuthContextValue = {
  status: AuthStatus
  account: Account | null
  csrfToken: string | null
  login: (username: string, password: string) => Promise<void>
  logout: () => Promise<void>
  /** サーバ側で既にセッションが無効と判明した場合（他の画面のAPI呼び出しが401を
   * 返した場合）に、ログアウトAPIを呼ばずにクライアント側の状態だけを破棄する。 */
  clearSession: () => void
}

/** テストヘルパ（`src/test/renderWithProviders.tsx`）が実際のセッション取得APIを呼ばずに
 * 任意の認証状態を注入できるよう、Context自体もexportする。 */
export const AuthContext = createContext<AuthContextValue | null>(null)

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext)
  if (value === null) {
    throw new Error('useAuth() は AuthProvider の内側でのみ使用できます')
  }
  return value
}
