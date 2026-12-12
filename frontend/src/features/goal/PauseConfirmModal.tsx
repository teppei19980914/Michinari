import { useQuery } from '@tanstack/react-query'
import { t } from '../../locales/t'
import { Button } from '../../components/Button'
import { Modal } from '../../components/Modal'
import { hasPublishedTargetsForGoal } from '../../api/publish'
import { QUERY_KEYS } from '../../constants/queryKeys'

/**
 * 一時停止の確認モーダル。一時停止はWeb公開中のデータがある場合に限り、公開停止とWeb上の
 * データの物理削除を伴う旨を確認してから実行する（開発Todo_Web公開_v1.0 D-27改訂、
 * `GoalEndModal`・`DeleteGoalModal`と同じ仕組み）。
 */
export function PauseConfirmModal({
  goalId,
  open,
  onClose,
  onConfirm,
  isPending,
}: {
  goalId: number
  open: boolean
  onClose: () => void
  onConfirm: () => void
  isPending: boolean
}) {
  const publishTargetsQuery = useQuery({
    queryKey: QUERY_KEYS.publishTargetsForGoal(goalId),
    queryFn: () => hasPublishedTargetsForGoal(goalId),
  })
  const hasPublishedTargets = publishTargetsQuery.data?.has_published_targets ?? false

  return (
    <Modal open={open} onClose={onClose} title={t('goals.pause.title')}>
      <div className="flex flex-col gap-3 text-sm text-text-secondary">
        <p>{t('goals.pause.body')}</p>
        {hasPublishedTargets && <p>{t('goals.publishCascadeWarning')}</p>}
        <div className="mt-2 flex justify-end gap-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            {t('common.action.cancel')}
          </Button>
          <Button type="button" disabled={isPending} onClick={onConfirm}>
            {t('goals.pause.confirmButton')}
          </Button>
        </div>
      </div>
    </Modal>
  )
}
