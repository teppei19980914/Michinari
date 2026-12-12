import { t } from '../../locales/t'
import type { PublishTargetRead } from '../../api/publish'
import { keyForTarget, resolveTargetTypeLabelKey } from './publishTargetKey'

/** 公開内容の確認画面（読み取り専用、選択画面から複雑度対策で分離）。
 *
 * 何が公開されるかを利用者が公開前に必ず目視できるようにする（開発Todo_Web公開_v1.0
 * 単位4「送信前の確認画面」）。目標ごとの詳細設定画面から遷移するため目標名を見出しに
 * 含め、各行は種別固定の表示名にする（`PublishTargetRow`と同じ考え方）。
 */
export function PublishConfirmList({
  goalName,
  selected,
}: {
  goalName: string
  selected: PublishTargetRead[]
}) {
  return (
    <div className="flex flex-col gap-2">
      <h3 className="font-medium text-text-primary">
        {t('publish.targets.confirmTitle', { goalName })}
      </h3>
      <p className="text-sm text-text-secondary">{t('publish.targets.confirmDescription')}</p>
      <ul className="flex flex-col gap-1 text-sm text-text-primary">
        {selected.map((target) => (
          <li key={keyForTarget(target)}>{t(resolveTargetTypeLabelKey(target))}</li>
        ))}
      </ul>
    </div>
  )
}
