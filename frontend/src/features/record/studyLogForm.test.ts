import { describe, expect, it } from 'vitest'
import {
  buildStudyLogPayload,
  hasAnyStudyLogInput,
  initStudyLogFormValues,
  type StudyLogFormValue,
} from './studyLogForm'
import type { ActiveExamMaterial } from '../../api/goals'
import type { components } from '../../types/api.d.ts'

type StudyLogRead = components['schemas']['StudyLogRead']

const MATERIAL_OBJECTIVE: ActiveExamMaterial = {
  material_id: 1,
  material_name: '教材A',
  quality_metric_type: 'OBJECTIVE',
  goal_id: 1,
  goal_name: '目標A',
}

const MATERIAL_SUBJECTIVE: ActiveExamMaterial = {
  material_id: 2,
  material_name: '教材B',
  quality_metric_type: 'SUBJECTIVE',
  goal_id: 1,
  goal_name: '目標A',
}

describe('initStudyLogFormValues', () => {
  it('leaves minutes and quality blank when there is no existing log', () => {
    const values = initStudyLogFormValues([MATERIAL_OBJECTIVE], [])
    expect(values[1]).toEqual({ minutes: '', qualityValue: '' })
  })

  it('prefills from an existing study log, converting a normalized subjective value back to 1-5', () => {
    const existing: StudyLogRead = {
      id: 100,
      material_id: 2,
      minutes_spent: 30,
      quality_value: 80,
    }
    const values = initStudyLogFormValues([MATERIAL_SUBJECTIVE], [existing])
    expect(values[2]).toEqual({ minutes: '30', qualityValue: '4' })
  })

  it('leaves minutes blank when the existing log has no minutes entered', () => {
    const existing: StudyLogRead = {
      id: 104,
      material_id: 1,
      minutes_spent: null,
      quality_value: null,
    }
    expect(initStudyLogFormValues([MATERIAL_OBJECTIVE], [existing])[1].minutes).toBe('')
  })

  it('keeps an objective quality value as-is', () => {
    const existing: StudyLogRead = {
      id: 101,
      material_id: 1,
      minutes_spent: 45,
      quality_value: 72,
    }
    // OBJECTIVE は正規化せずそのまま表示する（1〜5への逆変換は SUBJECTIVE のみ）。
    expect(initStudyLogFormValues([MATERIAL_OBJECTIVE], [existing])[1].qualityValue).toBe('72')
  })

  it('leaves the quality field blank when the existing log has no quality value', () => {
    const existing: StudyLogRead = {
      id: 102,
      material_id: 1,
      minutes_spent: 45,
      quality_value: null,
    }
    expect(initStudyLogFormValues([MATERIAL_OBJECTIVE], [existing])[1].qualityValue).toBe('')
  })

  it('blanks a subjective value that does not map back onto the 1-5 scale', () => {
    // 主観スケールは 20/40/60/80/100 のみが 1〜5 に逆変換できる。それ以外の保存値
    // （方式変更の前後などで混ざり得る）は選択欄に出せないため空欄にする。
    const existing: StudyLogRead = {
      id: 103,
      material_id: 2,
      minutes_spent: 30,
      quality_value: 75,
    }
    expect(initStudyLogFormValues([MATERIAL_SUBJECTIVE], [existing])[2].qualityValue).toBe('')
  })
})

describe('hasAnyStudyLogInput', () => {
  it('is false when every row is untouched', () => {
    const values: Record<number, StudyLogFormValue> = {
      1: { minutes: '', qualityValue: '' },
    }
    expect(hasAnyStudyLogInput(values)).toBe(false)
  })

  it('is true once a row has minutes entered', () => {
    const values: Record<number, StudyLogFormValue> = {
      1: { minutes: '30', qualityValue: '' },
    }
    expect(hasAnyStudyLogInput(values)).toBe(true)
  })

  it('is true once a row has a quality value entered', () => {
    const values: Record<number, StudyLogFormValue> = {
      1: { minutes: '', qualityValue: '4' },
    }
    expect(hasAnyStudyLogInput(values)).toBe(true)
  })
})

describe('buildStudyLogPayload', () => {
  it('excludes rows with neither minutes nor a quality value entered', () => {
    const values: Record<number, StudyLogFormValue> = {
      1: { minutes: '', qualityValue: '' },
      2: { minutes: '30', qualityValue: '4' },
    }
    expect(buildStudyLogPayload(values)).toEqual([
      {
        material_id: 2,
        minutes: 30,
        quality_value: 4,
      },
    ])
  })

  it('converts a blank quality value to null', () => {
    const values: Record<number, StudyLogFormValue> = {
      1: { minutes: '45', qualityValue: '' },
    }
    expect(buildStudyLogPayload(values)).toEqual([
      {
        material_id: 1,
        minutes: 45,
        quality_value: null,
      },
    ])
  })

  it('converts a blank minutes value to null while keeping the row when quality is entered', () => {
    const values: Record<number, StudyLogFormValue> = {
      1: { minutes: '', qualityValue: '3' },
    }
    expect(buildStudyLogPayload(values)).toEqual([
      {
        material_id: 1,
        minutes: null,
        quality_value: 3,
      },
    ])
  })
})
