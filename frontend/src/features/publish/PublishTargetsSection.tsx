import { t } from '../../locales/t'
import { Card } from '../../components/Card'
import { Button } from '../../components/Button'
import type { PublishTargetRead } from '../../api/publish'
import { PublishGoalRow } from './PublishGoalRow'
import { PublishTargetRow } from './PublishTargetRow'
import { PublishConfirmList } from './PublishConfirmList'
import { keyForTarget } from './publishTargetKey'
import { usePublishTargets } from './usePublishTargets'

/** 目標一覧→目標ごとの詳細設定（選択→確認→公開）、公開停止、「すべて同期」
 * （開発Todo_Web公開_v1.0 単位4、D-04改訂）。
 * 公開機能はEXAM×ACTIVE目標限定のため、候補一覧（`targets`）は既にその範囲に絞られている。
 */
export function PublishTargetsSection({ targets }: { targets: PublishTargetRead[] }) {
  const wizard = usePublishTargets(targets)

  if (targets.length === 0) {
    return (
      <Card className="flex flex-col gap-2">
        <h2 className="font-medium text-text-primary">{t('publish.targets.title')}</h2>
        <p className="text-sm text-text-faint">{t('publish.targets.emptyList')}</p>
      </Card>
    )
  }

  if (wizard.mode === 'confirm' && wizard.selectedGoal) {
    return (
      <Card className="flex flex-col gap-3">
        <PublishConfirmList goalName={wizard.selectedGoal.goalName} selected={wizard.selectedTargets} />
        <div className="flex justify-end gap-2">
          <Button type="button" variant="secondary" onClick={wizard.backToDetail}>
            {t('publish.targets.backButton')}
          </Button>
          <Button
            type="button"
            disabled={wizard.publishMutation.isPending}
            onClick={() => wizard.publishMutation.mutate()}
          >
            {t('publish.targets.publishButton')}
          </Button>
        </div>
      </Card>
    )
  }

  if (wizard.mode === 'detail' && wizard.selectedGoal) {
    return (
      <Card className="flex flex-col gap-3">
        <div className="flex items-center justify-between">
          <h2 className="font-medium text-text-primary">
            {t('publish.targets.detailTitle', { goalName: wizard.selectedGoal.goalName })}
          </h2>
          <Button type="button" variant="secondary" onClick={wizard.backToList}>
            {t('publish.targets.detailBackButton')}
          </Button>
        </div>
        <div className="flex flex-col">
          {wizard.detailTargets.map((target) => (
            <PublishTargetRow
              key={keyForTarget(target)}
              target={target}
              checked={wizard.selectedKeys.has(keyForTarget(target))}
              onToggle={(checked) => wizard.toggle(target, checked)}
              isStopping={wizard.stoppingKey === keyForTarget(target)}
              onStop={() =>
                wizard.stopMutation.mutate({
                  targetType: target.target_type,
                  localId: target.local_id,
                })
              }
            />
          ))}
        </div>
        <div className="flex justify-end">
          <Button type="button" onClick={wizard.goToConfirm}>
            {t('publish.targets.nextButton')}
          </Button>
        </div>
      </Card>
    )
  }

  return (
    <Card className="flex flex-col gap-3">
      <div className="flex items-center justify-between">
        <h2 className="font-medium text-text-primary">{t('publish.targets.title')}</h2>
        <div className="flex gap-2">
          <Button
            type="button"
            variant="secondary"
            disabled={wizard.importAnswersMutation.isPending}
            onClick={() => wizard.importAnswersMutation.mutate()}
          >
            {t('publish.targets.importAnswersButton')}
          </Button>
          <Button
            type="button"
            variant="secondary"
            disabled={wizard.syncMutation.isPending}
            onClick={() => wizard.syncMutation.mutate()}
          >
            {t('publish.targets.syncAllButton')}
          </Button>
        </div>
      </div>
      <p className="text-sm text-text-secondary">{t('publish.targets.selectGoalPrompt')}</p>
      <div className="flex flex-col">
        {wizard.goals.map((goal) => (
          <PublishGoalRow key={goal.goalId} group={goal} onSelect={() => wizard.openGoalDetail(goal.goalId)} />
        ))}
      </div>
    </Card>
  )
}
