import { t } from '../../locales/t'
import { Input } from '../../components/Input'
import { Button } from '../../components/Button'

/** 未接続時の入力欄（`PublishConnectionSection`から複雑度対策で分離、
 * CODING_RULES.md「保守性（複雑度）」）。パスワードはこの画面の送信にしか使わず、
 * ローカルには保存しない（D-19）。 */
export function PublishConnectionForm({
  serverUrl,
  onChangeServerUrl,
  username,
  onChangeUsername,
  password,
  onChangePassword,
  isSubmitting,
  onLogin,
  onCreateAccount,
}: {
  serverUrl: string
  onChangeServerUrl: (value: string) => void
  username: string
  onChangeUsername: (value: string) => void
  password: string
  onChangePassword: (value: string) => void
  isSubmitting: boolean
  onLogin: () => void
  onCreateAccount: () => void
}) {
  return (
    <>
      <p className="text-sm text-text-secondary">{t('publish.connection.disconnected')}</p>
      <label className="flex flex-col gap-1 text-sm text-text-secondary">
        {t('publish.connection.serverUrlLabel')}
        <Input value={serverUrl} onChange={(e) => onChangeServerUrl(e.target.value)} />
      </label>
      <label className="flex flex-col gap-1 text-sm text-text-secondary">
        {t('publish.connection.usernameLabel')}
        <Input value={username} onChange={(e) => onChangeUsername(e.target.value)} />
      </label>
      <label className="flex flex-col gap-1 text-sm text-text-secondary">
        {t('publish.connection.passwordLabel')}
        <Input
          type="password"
          value={password}
          onChange={(e) => onChangePassword(e.target.value)}
        />
      </label>
      <div className="flex flex-wrap justify-end gap-2">
        <Button type="button" variant="secondary" disabled={isSubmitting} onClick={onLogin}>
          {t('publish.connection.loginButton')}
        </Button>
        <Button type="button" disabled={isSubmitting} onClick={onCreateAccount}>
          {t('publish.connection.createAccountButton')}
        </Button>
      </div>
    </>
  )
}
