import { describe, expect, it } from 'vitest'
import {
  buildMaterialCreatePayload,
  buildSubjectCreatePayload,
  emptyMaterialDraft,
  emptySubjectDraft,
  materialDraftFromTemplate,
  subjectDraftFromTemplate,
} from './examWizardDrafts'

describe('subjectDraftFromTemplate', () => {
  it('carries over the name and passing score as a RANGE draft with empty dates', () => {
    expect(subjectDraftFromTemplate({ name: '科目A', passing_score_type: 'PERCENTAGE', passing_score: 60 })).toEqual({
      name: '科目A',
      passingScore: { type: 'PERCENTAGE', percentValue: '60', rawScoreValue: '', rawMaxValue: '' },
      examDateType: 'RANGE',
      examDateFrom: '',
      examDateTo: '',
      examDateFixed: '',
    })
  })
})

describe('emptySubjectDraft', () => {
  it('defaults to a 60% RANGE draft', () => {
    expect(emptySubjectDraft()).toMatchObject({
      name: '',
      passingScore: { type: 'PERCENTAGE', percentValue: '60', rawScoreValue: '', rawMaxValue: '' },
      examDateType: 'RANGE',
    })
  })
})

describe('materialDraftFromTemplate / emptyMaterialDraft', () => {
  it('carries over every field from the template material', () => {
    expect(
      materialDraftFromTemplate({
        name: '教科書',
        subject_names: ['科目A', '科目B'],
      }),
    ).toEqual({
      name: '教科書',
      subjectNames: ['科目A', '科目B'],
    })
  })

  it('starts with no subjects for a manually added material', () => {
    expect(emptyMaterialDraft()).toMatchObject({ subjectNames: [] })
  })
})

const PERCENT_60 = { type: 'PERCENTAGE' as const, percentValue: '60', rawScoreValue: '', rawMaxValue: '' }

describe('buildSubjectCreatePayload', () => {
  it('sends only the range dates when examDateType is RANGE', () => {
    expect(
      buildSubjectCreatePayload({
        name: '科目A',
        passingScore: PERCENT_60,
        examDateType: 'RANGE',
        examDateFrom: '2026-10-01',
        examDateTo: '2026-10-31',
        examDateFixed: '',
      }),
    ).toEqual({
      name: '科目A',
      exam_date_type: 'RANGE',
      exam_date_from: '2026-10-01',
      exam_date_to: '2026-10-31',
      exam_date_fixed: null,
      passing_score_type: 'PERCENTAGE',
      passing_score: 60,
      passing_score_max: null,
    })
  })

  it('sends only the fixed date when examDateType is FIXED', () => {
    const payload = buildSubjectCreatePayload({
      name: '科目A',
      passingScore: PERCENT_60,
      examDateType: 'FIXED',
      examDateFrom: '2026-10-01',
      examDateTo: '2026-10-31',
      examDateFixed: '2026-11-15',
    })

    expect(payload.exam_date_from).toBeNull()
    expect(payload.exam_date_to).toBeNull()
    expect(payload.exam_date_fixed).toBe('2026-11-15')
  })

  it('sends a null fixed date when it is left blank', () => {
    const payload = buildSubjectCreatePayload({
      name: '科目A',
      passingScore: PERCENT_60,
      examDateType: 'FIXED',
      examDateFrom: '',
      examDateTo: '',
      examDateFixed: '',
    })

    expect(payload.exam_date_fixed).toBeNull()
  })

  it('sends null range dates when they are left blank', () => {
    const payload = buildSubjectCreatePayload({
      name: '科目A',
      passingScore: { type: 'PERCENTAGE', percentValue: '', rawScoreValue: '', rawMaxValue: '' },
      examDateType: 'RANGE',
      examDateFrom: '',
      examDateTo: '',
      examDateFixed: '',
    })

    expect(payload.exam_date_from).toBeNull()
    expect(payload.exam_date_to).toBeNull()
    expect(payload.passing_score).toBeNull()
  })

  it('sends a raw score with its max out of a non-100 total (e.g. 700/1000)', () => {
    const payload = buildSubjectCreatePayload({
      name: '科目A',
      passingScore: { type: 'RAW_SCORE', percentValue: '', rawScoreValue: '700', rawMaxValue: '1000' },
      examDateType: 'RANGE',
      examDateFrom: '2026-10-01',
      examDateTo: '2026-10-31',
      examDateFixed: '',
    })

    expect(payload.passing_score_type).toBe('RAW_SCORE')
    expect(payload.passing_score).toBe(700)
    expect(payload.passing_score_max).toBe(1000)
  })
})

describe('buildMaterialCreatePayload', () => {
  it('resolves subject names to ids via the given map', () => {
    const payload = buildMaterialCreatePayload(
      { name: '教科書', subjectNames: ['科目A', '科目B'] },
      { 科目A: 10, 科目B: 11 },
      '2026-09-01',
    )

    expect(payload).toEqual({
      name: '教科書',
      subject_ids: [10, 11],
      start_date: '2026-09-01',
      due_date_is_manual: false,
      required_environment: 'ANY',
      quality_metric_type: 'NONE',
    })
  })

  it('drops subject names that have no matching id', () => {
    const payload = buildMaterialCreatePayload(
      { name: '教科書', subjectNames: ['未知の科目'] },
      {},
      '2026-09-01',
    )

    expect(payload.subject_ids).toEqual([])
  })
})
