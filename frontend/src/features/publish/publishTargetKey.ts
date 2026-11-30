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
