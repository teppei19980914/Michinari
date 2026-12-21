/** 教材タブ（MaterialsTab.tsx）の1件分の表示カード。
 *
 * 1関数100行の上限（CODING_RULES.md「保守性（複雑度）」）を超えていた MaterialsTab から、
 * 編集中でない教材の表示と操作ボタンを切り出したものである。削除・停止の実行そのものは
 * 呼び出し元のミューテーションが担い、ここは押されたことを伝えるだけに徹する。 */
import { t } from '../../locales/t'
import { Card } from '../../components/Card'
import { Button } from '../../components/Button'
import type { MaterialRead } from '../../api/goals'

export function MaterialCard({
  material,
  readOnly,
  onEdit,
  onDeactivate,
  onDelete,
}: {
  material: MaterialRead
  readOnly: boolean
  onEdit: () => void
  onDeactivate: () => void
  onDelete: () => void
}) {
  return (
    <Card>
      <div className="flex items-start justify-between">
        <p className="font-medium text-text-primary">{material.name}</p>
        {!readOnly && (
          <div className="flex flex-col gap-2">
            <Button variant="secondary" onClick={onEdit}>
              {t('common.action.edit')}
            </Button>
            {material.is_active && (
              <Button variant="secondary" onClick={onDeactivate}>
                {t('goals.materials.deactivate')}
              </Button>
            )}
            <Button variant="secondary" onClick={onDelete}>
              {t('common.action.delete')}
            </Button>
          </div>
        )}
      </div>
    </Card>
  )
}
