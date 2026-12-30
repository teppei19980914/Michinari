import { describe, expect, it } from 'vitest'
import {
  buildReadingLogPayload,
  combineRecallBody,
  getReadingLogQuestions,
  hasAnyReadingLogInput,
  initReadingLogFormValues,
  type ReadingLogFormValue,
} from './readingLogForm'
import type { BookRead } from '../../api/goals'
import type { components } from '../../types/api.d.ts'

type ReadingLogRead = components['schemas']['ReadingLogRead']

const BOOK: BookRead = {
  id: 1,
  goal_id: 10,
  title: '達人プログラマー',
  author: null,
  total_pages: 300,
  start_date: '2026-01-01',
  due_date: '2026-06-30',
  remaining_days: 20,
  last_reading_date: null,
  current_streak: 0,
  current_page: null,
  progress_rate: null,
}

describe('initReadingLogFormValues', () => {
  it('defaults to empty values when no existing log', () => {
    const values = initReadingLogFormValues([BOOK], [])
    expect(values[1]).toEqual({
      questionAnswers: ['', ''],
      freeText: '',
      minutes: '',
      currentPage: '',
    })
  })

  it('prefills the free-write field and minutes from an existing reading log', () => {
    const existing: ReadingLogRead = {
      id: 100,
      book_id: 1,
      recall_body: '第1章を読んだ',
      minutes_spent: 25,
      current_page: 20,
    }
    const values = initReadingLogFormValues([BOOK], [existing])
    expect(values[1]).toEqual({
      questionAnswers: ['', ''],
      freeText: '第1章を読んだ',
      minutes: '25',
      currentPage: '20',
    })
  })

  it('leaves minutes blank when the existing log has no minutes entered', () => {
    const existing: ReadingLogRead = {
      id: 101,
      book_id: 1,
      recall_body: 'ページは記録していない',
      minutes_spent: null,
      current_page: null,
    }
    const values = initReadingLogFormValues([BOOK], [existing])
    expect(values[1].minutes).toBe('')
    expect(values[1].currentPage).toBe('')
  })
})

describe('hasAnyReadingLogInput', () => {
  it('is false when every row is untouched', () => {
    const values: Record<number, ReadingLogFormValue> = {
      1: { questionAnswers: ['', ''], freeText: '', minutes: '', currentPage: '' },
    }
    expect(hasAnyReadingLogInput(values)).toBe(false)
  })

  it('is true once a row has free-write text', () => {
    const values: Record<number, ReadingLogFormValue> = {
      1: { questionAnswers: ['', ''], freeText: '今日読んだ', minutes: '', currentPage: '' },
    }
    expect(hasAnyReadingLogInput(values)).toBe(true)
  })

  it('is true once a row has a question answer', () => {
    const values: Record<number, ReadingLogFormValue> = {
      1: { questionAnswers: ['回答', ''], freeText: '', minutes: '', currentPage: '' },
    }
    expect(hasAnyReadingLogInput(values)).toBe(true)
  })
})

describe('combineRecallBody', () => {
  it('returns the free-write text as-is when no question is answered (backward compatibility)', () => {
    expect(
      combineRecallBody({ questionAnswers: ['', ''], freeText: '今日読んだ', minutes: '', currentPage: '' }),
    ).toBe('今日読んだ')
  })

  it('labels answered questions and appends the free-write text', () => {
    const [question1] = getReadingLogQuestions()
    expect(
      combineRecallBody({
        questionAnswers: ['回答1', ''],
        freeText: '自由記述',
        minutes: '',
        currentPage: '',
      }),
    ).toBe(`【${question1}】\n回答1\n\n自由記述`)
  })
})

describe('buildReadingLogPayload', () => {
  it('excludes rows with no input entered', () => {
    const values: Record<number, ReadingLogFormValue> = {
      1: { questionAnswers: ['', ''], freeText: '', minutes: '30', currentPage: '10' },
      2: { questionAnswers: ['', ''], freeText: '想起本文', minutes: '', currentPage: '25' },
    }
    expect(buildReadingLogPayload(values)).toEqual([
      { book_id: 2, recall_body: '想起本文', minutes: null, current_page: 25 },
    ])
  })

  it('converts blank optional fields to null', () => {
    const values: Record<number, ReadingLogFormValue> = {
      1: { questionAnswers: ['', ''], freeText: '想起本文', minutes: '', currentPage: '' },
    }
    expect(buildReadingLogPayload(values)).toEqual([
      { book_id: 1, recall_body: '想起本文', minutes: null, current_page: null },
    ])
  })

  it('includes minutes when entered', () => {
    const values: Record<number, ReadingLogFormValue> = {
      1: { questionAnswers: ['', ''], freeText: '想起本文', minutes: '45', currentPage: '' },
    }
    expect(buildReadingLogPayload(values)).toEqual([
      { book_id: 1, recall_body: '想起本文', minutes: 45, current_page: null },
    ])
  })
})
