import { t } from '../../locales/t'
import type { PublishGoalGroup } from './publishTargetKey'
import { resolveGoalStatusLabelKey } from './publishTargetKey'

/** 公開対象の目標一覧の1行（クリックで目標ごとの詳細設定画面へ遷移、
 * 開発Todo_Web公開_v1.0 D-04改訂）。 */
export function PublishGoalRow({ group, onSelect }: { group: PublishGoalGroup; onSelect: () => void }) {
  return (
    <button
      type="button"
      onClick={onSelect}
      className="flex w-full items-center justify-between border-b border-border py-2 text-left text-sm last:border-b-0 hover:bg-surface-muted"
    >
      <span className="text-text-primary">{group.goalName}</span>
      <span className="text-xs text-text-faint">{t(resolveGoalStatusLabelKey(group))}</span>
    </button>
  )
}
