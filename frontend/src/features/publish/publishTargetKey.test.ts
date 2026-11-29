import { describe, expect, it } from 'vitest'
import { makePublishTarget } from '../../test/fixtures'
import {
  keyForTarget,
  publishTargetKey,
  resolveTargetStatus,
  resolveTargetStatusLabelKey,
} from './publishTargetKey'

describe('publishTargetKey', () => {
  it('builds a key from target_type and local_id', () => {
    expect(publishTargetKey('VOCAB', 3)).toBe('VOCAB:3')
  })

  it('keyForTarget matches publishTargetKey for the same target', () => {
    const target = makePublishTarget({ target_type: 'VOCAB', local_id: 3 })
    expect(keyForTarget(target)).toBe(publishTargetKey('VOCAB', 3))
  })
})

describe('resolveTargetStatus', () => {
  it('returns NOT_PUBLISHED when never published', () => {
    const target = makePublishTarget({ is_published: false })
    expect(resolveTargetStatus(target)).toBe('NOT_PUBLISHED')
  })

  it('returns PUBLISHED when published and not stale', () => {
    const target = makePublishTarget({ is_published: true, is_stale: false })
    expect(resolveTargetStatus(target)).toBe('PUBLISHED')
  })

  it('returns STALE when published but local content changed', () => {
    const target = makePublishTarget({ is_published: true, is_stale: true })
    expect(resolveTargetStatus(target)).toBe('STALE')
  })

  it('returns SYNC_ERROR when the last sync failed, even if published and not stale', () => {
    const target = makePublishTarget({
      is_published: true,
      is_stale: false,
      last_sync_error: true,
    })
    expect(resolveTargetStatus(target)).toBe('SYNC_ERROR')
  })
})

describe('resolveTargetStatusLabelKey', () => {
  it('maps each status to its own locale key', () => {
    expect(resolveTargetStatusLabelKey(makePublishTarget({ is_published: false }))).toBe(
      'publish.targets.statusNotPublished',
    )
    expect(
      resolveTargetStatusLabelKey(makePublishTarget({ is_published: true, is_stale: false })),
    ).toBe('publish.targets.statusPublished')
    expect(
      resolveTargetStatusLabelKey(makePublishTarget({ is_published: true, is_stale: true })),
    ).toBe('publish.targets.statusStale')
    expect(
      resolveTargetStatusLabelKey(makePublishTarget({ is_published: true, last_sync_error: true })),
    ).toBe('publish.targets.statusSyncError')
  })
})
