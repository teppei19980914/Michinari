import { describe, expect, it } from 'vitest'
import { computeLabelColumnWidthRem, estimateTextWidthRem } from './scheduleGanttLabelWidth'

describe('estimateTextWidthRem', () => {
  it('半角文字は全角文字より狭い幅になる', () => {
    expect(estimateTextWidthRem('aaaa')).toBeLessThan(estimateTextWidthRem('ああああ'))
  })

  it('空文字は0を返す', () => {
    expect(estimateTextWidthRem('')).toBe(0)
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
})
