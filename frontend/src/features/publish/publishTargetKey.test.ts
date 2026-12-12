import { describe, expect, it } from 'vitest'
import { makePublishTarget } from '../../test/fixtures'
import {
  groupTargetsByGoal,
  keyForTarget,
  publishTargetKey,
  resolveGoalStatus,
  resolveGoalStatusLabelKey,
  resolveTargetStatus,
  resolveTargetStatusLabelKey,
  resolveTargetTypeLabelKey,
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

describe('resolveTargetTypeLabelKey', () => {
  it('maps GANTT and VOCAB to their own fixed locale key, not the raw label', () => {
    expect(resolveTargetTypeLabelKey(makePublishTarget({ target_type: 'GANTT', label: '資格A' }))).toBe(
      'publish.targets.ganttLabel',
    )
    expect(resolveTargetTypeLabelKey(makePublishTarget({ target_type: 'VOCAB', label: '英単語' }))).toBe(
      'publish.targets.vocabLabel',
    )
  })
})

describe('groupTargetsByGoal', () => {
  it('groups targets by goal_id, keeping the GANTT label as the goal name', () => {
    const gantt = makePublishTarget({ target_type: 'GANTT', local_id: 1, goal_id: 1, label: '資格A' })
    const vocab = makePublishTarget({ target_type: 'VOCAB', local_id: 2, goal_id: 1, label: '資格Aの単語帳' })

    const groups = groupTargetsByGoal([gantt, vocab])

    expect(groups).toHaveLength(1)
    expect(groups[0]).toEqual({ goalId: 1, goalName: '資格A', targets: [gantt, vocab] })
  })

  it('still uses the GANTT label as the goal name when VOCAB is listed first', () => {
    const vocab = makePublishTarget({ target_type: 'VOCAB', local_id: 2, goal_id: 1, label: '資格Aの単語帳' })
    const gantt = makePublishTarget({ target_type: 'GANTT', local_id: 1, goal_id: 1, label: '資格A' })

    const groups = groupTargetsByGoal([vocab, gantt])

    expect(groups[0].goalName).toBe('資格A')
    expect(groups[0].targets).toEqual([vocab, gantt])
  })

  it('keeps separate goals as separate groups, in order of first appearance', () => {
    const goal1 = makePublishTarget({ target_type: 'GANTT', local_id: 1, goal_id: 1, label: '資格A' })
    const goal2 = makePublishTarget({ target_type: 'GANTT', local_id: 2, goal_id: 2, label: '資格B' })

    const groups = groupTargetsByGoal([goal1, goal2])

    expect(groups.map((group) => group.goalId)).toEqual([1, 2])
  })
})

describe('resolveGoalStatus / resolveGoalStatusLabelKey', () => {
  it('returns NOT_PUBLISHED when no target in the group is published', () => {
    const group = { goalId: 1, goalName: '資格A', targets: [makePublishTarget({ is_published: false })] }
    expect(resolveGoalStatus(group)).toBe('NOT_PUBLISHED')
    expect(resolveGoalStatusLabelKey(group)).toBe('publish.targets.statusNotPublished')
  })

  it('returns PUBLISHED when every target in the group is published', () => {
    const group = {
      goalId: 1,
      goalName: '資格A',
      targets: [
        makePublishTarget({ target_type: 'GANTT', local_id: 1, is_published: true }),
        makePublishTarget({ target_type: 'VOCAB', local_id: 2, is_published: true }),
      ],
    }
    expect(resolveGoalStatus(group)).toBe('PUBLISHED')
    expect(resolveGoalStatusLabelKey(group)).toBe('publish.targets.statusPublished')
  })

  it('returns PARTIALLY_PUBLISHED when only some targets in the group are published', () => {
    const group = {
      goalId: 1,
      goalName: '資格A',
      targets: [
        makePublishTarget({ target_type: 'GANTT', local_id: 1, is_published: true }),
        makePublishTarget({ target_type: 'VOCAB', local_id: 2, is_published: false }),
      ],
    }
    expect(resolveGoalStatus(group)).toBe('PARTIALLY_PUBLISHED')
    expect(resolveGoalStatusLabelKey(group)).toBe('publish.targets.goalStatusPartiallyPublished')
  })
})
