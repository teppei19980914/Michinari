import { describe, expect, it } from 'vitest'
import { computeLabelColumnWidthRem, estimateTextWidthRem } from './scheduleGanttLabelWidth'

describe('estimateTextWidthRem', () => {
  it('半角文字は全角文字より狭い幅になる', () => {
    expect(estimateTextWidthRem('aaaa')).toBeLessThan(estimateTextWidthRem('ああああ'))
  })

  it('空文字は0を返す', () => {
    expect(estimateTextWidthRem('')).toBe(0)
  })

  it('ハングル音節も全角相当として扱う', () => {
    expect(estimateTextWidthRem('가')).toBe(estimateTextWidthRem('あ'))
  })

  it('ハングル字母も全角相当として扱う', () => {
    expect(estimateTextWidthRem('\u1100')).toBe(estimateTextWidthRem('あ'))
  })
})

describe('computeLabelColumnWidthRem', () => {
  it('短い項目名だけならminRemのまま（既存の固定幅と同じ見た目を維持）', () => {
    expect(computeLabelColumnWidthRem(['予定'], { minRem: 10, maxRem: 20 })).toBe(10)
  })

  it('長い項目名があれば最長のものに合わせて広がる', () => {
    const longTitle = 'フェーズ1：受験資格の獲得＆学習計画の確定'
    const width = computeLabelColumnWidthRem([longTitle], { minRem: 10, maxRem: 20 })
    expect(width).toBeGreaterThan(10)
  })

  it('maxRemを超えない', () => {
    const veryLongTitle = 'あ'.repeat(100)
    expect(computeLabelColumnWidthRem([veryLongTitle], { minRem: 10, maxRem: 20 })).toBe(20)
  })

  it('項目が無ければminRemを返す', () => {
    expect(computeLabelColumnWidthRem([], { minRem: 10, maxRem: 20 })).toBe(10)
  })

  it('複数項目のうち最長のものを基準にする', () => {
    const withLong = computeLabelColumnWidthRem(['短い', 'とても長いタイトル名その一'], {
      minRem: 10,
      maxRem: 20,
    })
    const withShortOnly = computeLabelColumnWidthRem(['短い'], { minRem: 10, maxRem: 20 })
    expect(withLong).toBeGreaterThan(withShortOnly)
  })

  it('optionsを省略した場合は既定の下限・上限を使う', () => {
    expect(computeLabelColumnWidthRem(['短い'])).toBeGreaterThanOrEqual(0)
    expect(computeLabelColumnWidthRem(['あ'.repeat(100)])).toBeLessThanOrEqual(20)
  })

  it('minRemのみ省略した場合は既定の下限を使う', () => {
    expect(computeLabelColumnWidthRem(['短い'], { maxRem: 30 })).toBeGreaterThanOrEqual(8)
  })

  it('maxRemのみ省略した場合は既定の上限（またはminRem）を使う', () => {
    expect(computeLabelColumnWidthRem(['あ'.repeat(100)], { minRem: 3 })).toBeLessThanOrEqual(20)
  })

  it('既定の上限よりminRemが大きい場合は上限をminRemまで引き上げる', () => {
    expect(computeLabelColumnWidthRem(['あ'.repeat(100)], { minRem: 25 })).toBe(25)
  })
})
