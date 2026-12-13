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
        { name: '科目A', passingScore: '60', examDateType: 'RANGE', examDateFrom: '2026-10-01', examDateTo: '2026-10-31', examDateFixed: '' },
        { name: '科目B', passingScore: '60', examDateType: 'RANGE', examDateFrom: '2026-10-01', examDateTo: '2026-10-31', examDateFixed: '' },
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

    await replaceSubjects(GOAL_ID, [{ name: '科目A', passingScore: '60', examDateType: 'FIXED', examDateFrom: '', examDateTo: '', examDateFixed: '2026-11-01' }], [])

    expect(deleteSubject).not.toHaveBeenCalled()
  })
})

describe('replaceMaterials', () => {
  it('resolves subject ids from the given map and recreates after deleting old ones', async () => {
    createMaterial.mockResolvedValue({ id: 301 })

    await replaceMaterials(
      GOAL_ID,
      [{ name: '教科書', unitLabel: 'ページ', totalAmount: '500', plannedCycles: '1', subjectNames: ['科目A'] }],
      [11],
      { 科目A: 101 },
      '2026-09-01',
    )

    expect(deleteMaterial).toHaveBeenCalledWith(11)
    expect(createMaterial).toHaveBeenCalledWith(GOAL_ID, {
      name: '教科書',
      unit_label: 'ページ',
      total_amount: 500,
      planned_cycles: 1,
      subject_ids: [101],
      start_date: '2026-09-01',
      due_date_is_manual: false,
      required_environment: 'ANY',
      quality_metric_type: 'NONE',
    })
  })
})
