import { useState, type FormEvent } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from './useAuth'
import { apiErrorMessage } from '../../api/client'
import { ROUTES } from '../../constants/routes'
import { t } from '../../locales/t'

/** ログイン画面（単位3）。ログイン済みなら一覧画面へリダイレクトする（既存ローカルアプリには
 * 前例が無い新規実装。アカウント作成UIは作らない＝D-16によりローカルの「公開」画面＝単位4の
 * 責務）。 */
export function LoginPage() {
  const { status, login } = useAuth()
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  if (status === 'authenticated') {
    return <Navigate to={ROUTES.list()} replace />
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitting(true)
    setErrorMessage(null)
    try {
      await login(username, password)
      navigate(ROUTES.list(), { replace: true })
    } catch (error) {
      setErrorMessage(apiErrorMessage(error))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="mx-auto flex min-h-screen max-w-sm flex-col justify-center gap-6 px-4">
      <h1 className="text-xl font-semibold text-text-primary">{t('login.heading')}</h1>
      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        <label className="flex flex-col gap-1 text-sm text-text-secondary">
          {t('login.usernameLabel')}
          <input
            type="text"
            autoComplete="username"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            className="rounded border border-border bg-surface px-3 py-2 text-text-primary"
            required
          />
        </label>
        <label className="flex flex-col gap-1 text-sm text-text-secondary">
          {t('login.passwordLabel')}
          <input
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            className="rounded border border-border bg-surface px-3 py-2 text-text-primary"
            required
          />
        </label>
        {errorMessage && <p className="text-sm text-danger-text">{errorMessage}</p>}
        <button
          type="submit"
          disabled={submitting}
          className="rounded bg-accent px-4 py-2 text-white disabled:bg-accent-disabled"
        >
          {submitting ? t('login.submittingButton') : t('login.submitButton')}
        </button>
      </form>
    </div>
  )
}
