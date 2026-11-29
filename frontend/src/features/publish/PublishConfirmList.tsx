import { t } from '../../locales/t'
import type { PublishTargetRead } from '../../api/publish'
import { keyForTarget } from './publishTargetKey'

/** 公開内容の確認画面（読み取り専用、選択画面から複雑度対策で分離）。
 *
 * 何が公開されるかを利用者が公開前に必ず目視できるようにする（開発Todo_Web公開_v1.0
 * 単位4「送信前の確認画面」）。仕事目標が含まれる場合は注意文を重ねて表示する（D-04）。
 */
export function PublishConfirmList({ selected }: { selected: PublishTargetRead[] }) {
  const hasWorkGoal = selected.some((target) => target.is_work_goal)
  return (
    <div className="flex flex-col gap-2">
      <h3 className="font-medium text-text-primary">{t('publish.targets.confirmTitle')}</h3>
      <p className="text-sm text-text-secondary">{t('publish.targets.confirmDescription')}</p>
      {hasWorkGoal && (
        <p className="text-sm text-danger-text">{t('publish.targets.confirmWorkGoalNotice')}</p>
      )}
      <ul className="flex flex-col gap-1 text-sm text-text-primary">
        {selected.map((target) => (
          <li key={`${target.target_type}:${target.local_id}`}>{target.label}</li>
        ))}
      </ul>
    </div>
  )
}
