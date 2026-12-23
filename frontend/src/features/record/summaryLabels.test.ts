import { describe, expect, it } from 'vitest'
import type { ActiveExamMaterial, ActiveReadingBook, ActiveWorkAssignment } from '../../api/goals'
import {
  buildBookLabels,
  buildMaterialLabels,
  buildWorkAssignmentLabels,
} from './summaryLabels'

const EXAM_MATERIAL = {
  material_id: 10,
  material_name: 'material-name',
  quality_metric_type: 'SUBJECTIVE',
} as ActiveExamMaterial

const READING_BOOK = {
  book: { id: 20, title: 'book-title' },
} as ActiveReadingBook

const WORK_ASSIGNMENT = {
  workAssignment: { id: 30, client_name: 'client-name' },
} as ActiveWorkAssignment

describe('buildMaterialLabels', () => {
  it('maps the material id to the fields the summary needs', () => {
    expect(buildMaterialLabels([EXAM_MATERIAL]).get(EXAM_MATERIAL.material_id)).toEqual({
      name: 'material-name',
      qualityMetricType: 'SUBJECTIVE',
    })
  })

  it('returns an empty map when there is no active material', () => {
    expect(buildMaterialLabels([]).size).toBe(0)
  })
})

describe('buildBookLabels', () => {
  it('maps the book id to its title', () => {
    expect(buildBookLabels([READING_BOOK]).get(READING_BOOK.book.id)).toEqual({
      title: 'book-title',
    })
  })
})

describe('buildWorkAssignmentLabels', () => {
  it('maps the assignment id to its client name', () => {
    expect(
      buildWorkAssignmentLabels([WORK_ASSIGNMENT]).get(WORK_ASSIGNMENT.workAssignment.id),
    ).toEqual({ clientName: 'client-name' })
  })

  it('keeps a missing client name as null so the caller can show its own fallback', () => {
    const withoutClient = {
      workAssignment: { id: 31, client_name: null },
    } as ActiveWorkAssignment
    expect(buildWorkAssignmentLabels([withoutClient]).get(31)).toEqual({ clientName: null })
  })
})
