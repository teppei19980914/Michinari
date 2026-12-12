import { t } from '../../locales/t'
import { Button } from '../../components/Button'
import type { PublishTargetRead } from '../../api/publish'
import { resolveTargetStatusLabelKey, resolveTargetTypeLabelKey } from './publishTargetKey'

/** 公開対象選択画面の1行（`PublishTargetsSection`から複雑度対策で分離、
 * CODING_RULES.md「保守性（複雑度）」）。表示名は目標名・単語帳名（`target.label`）ではなく
 * 種別固定の文言にする。目標ごとの詳細設定画面に絞り込まれているため目標名は画面見出しに
 * 既に表示されており、ここでも出すとガント/単語帳のどちらの行か分かりにくい
 * （元の不具合報告：両方が同じ名前の行に見える）。
 */
export function PublishTargetRow({
  target,
  checked,
  onToggle,
  onStop,
  isStopping,
}: {
  target: PublishTargetRead
  checked: boolean
  onToggle: (checked: boolean) => void
  onStop: () => void
  isStopping: boolean
}) {
  return (
    <div className="flex items-center gap-3 border-b border-border py-2 text-sm last:border-b-0">
      <label className="flex flex-1 items-center gap-2 text-text-secondary">
        <input type="checkbox" checked={checked} onChange={(e) => onToggle(e.target.checked)} />
        <span className="text-text-primary">{t(resolveTargetTypeLabelKey(target))}</span>
      </label>
      <span className="text-xs text-text-faint">{t(resolveTargetStatusLabelKey(target))}</span>
      {target.last_published_at && (
        <span className="text-xs text-text-faint">
          {t('publish.targets.lastPublishedAtLabel', {
            datetime: new Date(target.last_published_at).toLocaleString(),
          })}
        </span>
      )}
      {target.is_published && (
        <Button type="button" variant="secondary" disabled={isStopping} onClick={onStop}>
          {t('publish.targets.stopButton')}
        </Button>
      )}
    </div>
  )
}
