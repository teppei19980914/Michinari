import type { PublishTargetRead, PublishTargetType } from '../../api/publish'

/** 対象を一意に表す文字列キー（target_type＋local_id、UIのSet/Map用）。
 *
 * バックエンドの一意制約（`publish_target`テーブルの`UniqueConstraint(target_type, local_id)`）
 * と同じ組をキーにする（CODING_RULES.md DRYの原則、同じ判定基準を画面側でも使う）。
 */
export function publishTargetKey(targetType: PublishTargetType, localId: number): string {
  return `${targetType}:${localId}`
}

export function keyForTarget(target: PublishTargetRead): string {
  return publishTargetKey(target.target_type, target.local_id)
}

export type PublishTargetStatus = 'NOT_PUBLISHED' | 'PUBLISHED' | 'STALE' | 'SYNC_ERROR'

export function resolveTargetStatus(target: PublishTargetRead): PublishTargetStatus {
  if (target.last_sync_error) {
    return 'SYNC_ERROR'
  }
  if (!target.is_published) {
    return 'NOT_PUBLISHED'
  }
  return target.is_stale ? 'STALE' : 'PUBLISHED'
}

const STATUS_LABEL_KEYS: Record<PublishTargetStatus, string> = {
  NOT_PUBLISHED: 'publish.targets.statusNotPublished',
  PUBLISHED: 'publish.targets.statusPublished',
  STALE: 'publish.targets.statusStale',
  SYNC_ERROR: 'publish.targets.statusSyncError',
}

export function resolveTargetStatusLabelKey(target: PublishTargetRead): string {
  return STATUS_LABEL_KEYS[resolveTargetStatus(target)]
}

const TARGET_TYPE_LABEL_KEYS: Record<PublishTargetType, string> = {
  GANTT: 'publish.targets.ganttLabel',
  VOCAB: 'publish.targets.vocabLabel',
}

/** 対象種別（GANTT/VOCAB）固定の表示名。目標名・単語帳名（`target.label`）だと
 * ガント/単語帳のどちらの行か分かりにくいため使わない（元の不具合報告）。 */
export function resolveTargetTypeLabelKey(target: PublishTargetRead): string {
  return TARGET_TYPE_LABEL_KEYS[target.target_type]
}

export interface PublishGoalGroup {
  goalId: number
  goalName: string
  targets: PublishTargetRead[]
}

/** 対象を目標単位でグルーピングする（目標一覧→目標ごとの詳細設定画面、開発Todo_Web公開_v1.0
 * D-04改訂）。公開機能はEXAM×ACTIVE目標限定のため候補は`goal_id`ごとにGANTT・VOCABの
 * 2件で揃うが、並び順はバックエンドが返した順序（目標の並び順）をそのまま使う。
 * GANTTの`label`は常に目標名（`publish_local_service._build_view`）のため、目標名の
 * 表示にはGANTT対象のlabelを優先する。
 */
export function groupTargetsByGoal(targets: PublishTargetRead[]): PublishGoalGroup[] {
  const groups = new Map<number, PublishGoalGroup>()
  for (const target of targets) {
    const group = groups.get(target.goal_id)
    if (!group) {
      groups.set(target.goal_id, { goalId: target.goal_id, goalName: target.label, targets: [target] })
      continue
    }
    group.targets.push(target)
    if (target.target_type === 'GANTT') {
      group.goalName = target.label
    }
  }
  return [...groups.values()]
}

export type PublishGoalStatus = 'NOT_PUBLISHED' | 'PARTIALLY_PUBLISHED' | 'PUBLISHED'

export function resolveGoalStatus(group: PublishGoalGroup): PublishGoalStatus {
  const publishedCount = group.targets.filter((target) => target.is_published).length
  if (publishedCount === 0) {
    return 'NOT_PUBLISHED'
  }
  return publishedCount === group.targets.length ? 'PUBLISHED' : 'PARTIALLY_PUBLISHED'
}

const GOAL_STATUS_LABEL_KEYS: Record<PublishGoalStatus, string> = {
  NOT_PUBLISHED: 'publish.targets.statusNotPublished',
  PARTIALLY_PUBLISHED: 'publish.targets.goalStatusPartiallyPublished',
  PUBLISHED: 'publish.targets.statusPublished',
}

export function resolveGoalStatusLabelKey(group: PublishGoalGroup): string {
  return GOAL_STATUS_LABEL_KEYS[resolveGoalStatus(group)]
}
