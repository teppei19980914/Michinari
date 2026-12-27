import { describe, expect, it } from 'vitest'
import {
  canProceedFromMaterials,
  canProceedFromSubjects,
  isMaterialDraftValid,
  isPassingScoreDraftValid,
  isSubjectDraftValid,
} from './examWizardValidation'

const PERCENT_60 = { type: 'PERCENTAGE' as const, percentValue: '60', rawScoreValue: '', rawMaxValue: '' }

const rangeSubject = {
  name: '科目A',
  passingScore: PERCENT_60,
  examDateType: 'RANGE' as const,
  examDateFrom: '2026-10-01',
  examDateTo: '2026-10-31',
  examDateFixed: '',
}

describe('isPassingScoreDraftValid', () => {
  it('accepts an unset percentage or raw score', () => {
    expect(isPassingScoreDraftValid({ type: 'PERCENTAGE', percentValue: '', rawScoreValue: '', rawMaxValue: '' })).toBe(true)
    expect(isPassingScoreDraftValid({ type: 'RAW_SCORE', percentValue: '', rawScoreValue: '', rawMaxValue: '' })).toBe(true)
  })

  it('rejects a percentage outside 0-100', () => {
    expect(isPassingScoreDraftValid({ ...PERCENT_60, percentValue: '101' })).toBe(false)
    expect(isPassingScoreDraftValid({ ...PERCENT_60, percentValue: '-1' })).toBe(false)
    expect(isPassingScoreDraftValid({ ...PERCENT_60, percentValue: '100' })).toBe(true)
  })

  it('accepts a raw score above 100 as long as it is within its own max (e.g. 700/1000)', () => {
    expect(
      isPassingScoreDraftValid({ type: 'RAW_SCORE', percentValue: '', rawScoreValue: '700', rawMaxValue: '1000' }),
    ).toBe(true)
  })

  it('rejects a raw score greater than its max', () => {
    expect(
      isPassingScoreDraftValid({ type: 'RAW_SCORE', percentValue: '', rawScoreValue: '900', rawMaxValue: '800' }),
    ).toBe(false)
  })

  it('rejects a raw score with a zero or blank max', () => {
    expect(
      isPassingScoreDraftValid({ type: 'RAW_SCORE', percentValue: '', rawScoreValue: '700', rawMaxValue: '0' }),
    ).toBe(false)
    expect(
      isPassingScoreDraftValid({ type: 'RAW_SCORE', percentValue: '', rawScoreValue: '700', rawMaxValue: '' }),
    ).toBe(false)
  })

  it('rejects a raw max entered without a score', () => {
    expect(
      isPassingScoreDraftValid({ type: 'RAW_SCORE', percentValue: '', rawScoreValue: '', rawMaxValue: '1000' }),
    ).toBe(false)
  })
})

describe('isSubjectDraftValid', () => {
  it('requires a name', () => {
    expect(isSubjectDraftValid({ ...rangeSubject, name: '' })).toBe(false)
  })

  it('requires both range dates when RANGE', () => {
    expect(isSubjectDraftValid({ ...rangeSubject, examDateTo: '' })).toBe(false)
    expect(isSubjectDraftValid(rangeSubject)).toBe(true)
  })

  it('requires the fixed date when FIXED', () => {
    const fixed = { ...rangeSubject, examDateType: 'FIXED' as const, examDateFixed: '' }
    expect(isSubjectDraftValid(fixed)).toBe(false)
    expect(isSubjectDraftValid({ ...fixed, examDateFixed: '2026-11-01' })).toBe(true)
  })

  it('rejects an inconsistent raw score (e.g. max left blank)', () => {
    const inconsistent = {
      ...rangeSubject,
      passingScore: { type: 'RAW_SCORE' as const, percentValue: '', rawScoreValue: '700', rawMaxValue: '' },
    }
    expect(isSubjectDraftValid(inconsistent)).toBe(false)
  })

  it('accepts a valid raw score out of a non-100 total', () => {
    const valid = {
      ...rangeSubject,
      passingScore: { type: 'RAW_SCORE' as const, percentValue: '', rawScoreValue: '700', rawMaxValue: '1000' },
    }
    expect(isSubjectDraftValid(valid)).toBe(true)
  })
})

describe('canProceedFromSubjects', () => {
  it('rejects an empty list (activate requires at least one subject)', () => {
    expect(canProceedFromSubjects([])).toBe(false)
  })

  it('rejects when any subject is invalid', () => {
    expect(canProceedFromSubjects([rangeSubject, { ...rangeSubject, name: '' }])).toBe(false)
  })

  it('accepts when every subject is valid', () => {
    expect(canProceedFromSubjects([rangeSubject])).toBe(true)
  })
})

const material = {
  name: '教科書',
  subjectNames: ['科目A'],
}

describe('isMaterialDraftValid', () => {
  it('requires a name and at least one subject', () => {
    expect(isMaterialDraftValid(material)).toBe(true)
    expect(isMaterialDraftValid({ ...material, name: '' })).toBe(false)
    expect(isMaterialDraftValid({ ...material, subjectNames: [] })).toBe(false)
  })
})

describe('canProceedFromMaterials', () => {
  it('rejects an empty list (activate requires at least one material)', () => {
    expect(canProceedFromMaterials([])).toBe(false)
  })

  it('accepts when every material is valid', () => {
    expect(canProceedFromMaterials([material])).toBe(true)
  })
})
