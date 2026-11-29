import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { fetchSession, login as loginRequest, logout as logoutRequest, type Account } from '../../api/auth'
import { AuthContext, type AuthStatus } from './useAuth'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>('loading')
  const [account, setAccount] = useState<Account | null>(null)
  const [csrfToken, setCsrfToken] = useState<string | null>(null)

  useEffect(() => {
    fetchSession()
      .then((session) => {
        setAccount(session.account)
        setCsrfToken(session.csrf_token)
        setStatus('authenticated')
      })
      .catch(() => {
        setStatus('unauthenticated')
      })
  }, [])

  const login = useCallback(async (username: string, password: string) => {
    const session = await loginRequest(username, password)
    setAccount(session.account)
    setCsrfToken(session.csrf_token)
    setStatus('authenticated')
  }, [])

  const clearSession = useCallback(() => {
    setAccount(null)
    setCsrfToken(null)
    setStatus('unauthenticated')
  }, [])

  const logout = useCallback(async () => {
    if (csrfToken) {
      await logoutRequest(csrfToken).catch(() => {
        // ログアウトAPI自体が失敗しても（通信エラー等）、クライアント側は未ログイン扱いにする。
      })
    }
    clearSession()
  }, [csrfToken, clearSession])

  // Context値をuseMemoで安定化する（パフォーマンス観点。これが無いと、親（App.tsx）が
  // 何らかの理由で再描画されるたびに新しいオブジェクトが生成され、useAuth()を使う全ての
  // 子コンポーネントが不要に再描画される。login/logout/clearSessionはuseCallbackで
  // 安定済みのため、依存配列はstate3つのみでよい）。
  const value = useMemo(
    () => ({ status, account, csrfToken, login, logout, clearSession }),
    [status, account, csrfToken, login, logout, clearSession],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
