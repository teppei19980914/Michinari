import { t } from '../../locales/t'
import { Button } from '../../components/Button'

type DashboardLayoutToolbarProps = {
  isEditing: boolean
  onStartEditing: () => void
  onFinishEditing: () => void
  onReset: () => void
}

/** ダッシュボードのタイトル横にある、カスタマイズ機能（仕様書1.1改87）の「編集する」/「完了」
 * 切り替えボタンと「初期配置に戻す」ボタン。DashboardPage本体の行数を抑えるための切り出し
 * （CODING_RULES.md「1関数100行以内」）も兼ねる。 */
export function DashboardLayoutToolbar({
  isEditing,
  onStartEditing,
  onFinishEditing,
  onReset,
}: DashboardLayoutToolbarProps) {
  return (
    <div className="flex items-center gap-2">
      {isEditing && (
        <Button variant="secondary" onClick={onReset}>
          {t('dashboard.layoutEditor.resetButton')}
        </Button>
      )}
      <Button variant="secondary" onClick={isEditing ? onFinishEditing : onStartEditing}>
        {isEditing ? t('dashboard.layoutEditor.doneButton') : t('dashboard.layoutEditor.editButton')}
      </Button>
    </div>
  )
}
