import { beforeEach, describe, expect, it, vi } from 'vitest'
import { replaceMaterials, replaceSubjects } from './examWizardSubmit'

const createSubject = vi.hoisted(() => vi.fn())
const deleteSubject = vi.hoisted(() => vi.fn())
const createMaterial = vi.hoisted(() => vi.fn())
const deleteMaterial = vi.hoisted(() => vi.fn())
vi.mock('../../../api/goals', () => ({
  createSubject,
  deleteSubject,
  createMaterial,
  deleteMaterial,
}))

const GOAL_ID = 5

const PERCENT_60 = { type: 'PERCENTAGE' as const, percentValue: '60', rawScoreValue: '', rawMaxValue: '' }

beforeEach(() => {
  vi.clearAllMocks()
})

describe('replaceSubjects', () => {
  it('deletes previously created subjects before creating the current drafts', async () => {
    createSubject.mockResolvedValueOnce({ id: 101, name: '科目A' })
    createSubject.mockResolvedValueOnce({ id: 102, name: '科目B' })

    const result = await replaceSubjects(
      GOAL_ID,
      [
        { name: '科目A', passingScore: PERCENT_60, examDateType: 'RANGE', examDateFrom: '2026-10-01', examDateTo: '2026-10-31', examDateFixed: '' },
        { name: '科目B', passingScore: PERCENT_60, examDateType: 'RANGE', examDateFrom: '2026-10-01', examDateTo: '2026-10-31', examDateFixed: '' },
      ],
      [1, 2],
    )

    expect(deleteSubject).toHaveBeenCalledTimes(2)
    expect(deleteSubject).toHaveBeenNthCalledWith(1, 1)
    expect(deleteSubject).toHaveBeenNthCalledWith(2, 2)
    expect(createSubject).toHaveBeenCalledTimes(2)
    expect(result.map((s) => s.id)).toEqual([101, 102])
  })

  it('skips deletion when there is nothing to delete', async () => {
    createSubject.mockResolvedValue({ id: 201, name: '科目A' })

    await replaceSubjects(GOAL_ID, [{ name: '科目A', passingScore: PERCENT_60, examDateType: 'FIXED', examDateFrom: '', examDateTo: '', examDateFixed: '2026-11-01' }], [])

    expect(deleteSubject).not.toHaveBeenCalled()
  })

  it('creates a subject with a raw score out of a non-100 total (e.g. 700/1000)', async () => {
    createSubject.mockResolvedValueOnce({ id: 301, name: '科目A' })

    await replaceSubjects(
      GOAL_ID,
      [
        {
          name: '科目A',
          passingScore: { type: 'RAW_SCORE', percentValue: '', rawScoreValue: '700', rawMaxValue: '1000' },
          examDateType: 'FIXED',
          examDateFrom: '',
          examDateTo: '',
          examDateFixed: '2026-11-01',
        },
      ],
      [],
    )

    expect(createSubject).toHaveBeenCalledWith(
      GOAL_ID,
      expect.objectContaining({
        passing_score_type: 'RAW_SCORE',
        passing_score: 700,
        passing_score_max: 1000,
      }),
    )
  })
})

describe('replaceMaterials', () => {
  it('resolves subject ids from the given map and recreates after deleting old ones', async () => {
    createMaterial.mockResolvedValue({ id: 301 })

    await replaceMaterials(
      GOAL_ID,
      [{ name: '教科書', subjectNames: ['科目A'] }],
      [11],
      { 科目A: 101 },
      '2026-09-01',
    )

    expect(deleteMaterial).toHaveBeenCalledWith(11)
    expect(createMaterial).toHaveBeenCalledWith(GOAL_ID, {
      name: '教科書',
      subject_ids: [101],
      start_date: '2026-09-01',
      due_date_is_manual: false,
      required_environment: 'ANY',
      quality_metric_type: 'NONE',
    })
  })
})
