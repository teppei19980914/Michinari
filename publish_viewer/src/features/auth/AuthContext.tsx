import { useCallback, useEffect, useState, type ReactNode } from 'react'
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

  return (
    <AuthContext.Provider value={{ status, account, csrfToken, login, logout, clearSession }}>
      {children}
    </AuthContext.Provider>
  )
}
