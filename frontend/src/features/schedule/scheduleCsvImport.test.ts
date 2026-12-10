import { describe, expect, it } from 'vitest'
import { t } from '../../locales/t'
import { parseScheduleCsv } from './scheduleCsvImport'

const TODAY = '2026-12-08'
const HEADER = 'title,description,plannedStartDate,plannedEndDate,status,actualStartDate,actualEndDate'
const NOT_STARTED = t('schedule.status.NOT_STARTED')
const DONE = t('schedule.status.DONE')

function csv(...rows: string[]): string {
  return [HEADER, ...rows].join('\n')
}

describe('parseScheduleCsv', () => {
  it('形式・意味検証ともに問題ない行は取り込む対象として返す', () => {
    const result = parseScheduleCsv(
      csv(
        `作業A,補足,2026-12-01,2026-12-10,${NOT_STARTED},,`,
        `作業B,,2026-12-02,2026-12-11,${DONE},2026-12-02,2026-12-05`,
      ),
      TODAY,
      0,
      100,
    )
    expect(result.ok).toBe(true)
    if (!result.ok) return
    expect(result.rows).toHaveLength(2)
    expect(result.rows[0]).toEqual({
      title: '作業A',
      description: '補足',
      plannedStartDate: '2026-12-01',
      plannedEndDate: '2026-12-10',
      status: 'NOT_STARTED',
      actualStartDate: null,
      actualEndDate: null,
    })
    expect(result.rows[1].status).toBe('DONE')
  })

  it('見出し行のみ（データ行が0件）はエラーとして扱う', () => {
    const result = parseScheduleCsv(HEADER, TODAY, 0, 100)
    expect(result).toEqual({ ok: false, fileError: t('schedule.csvImport.errors.empty'), rowErrors: [] })
  })

  it('既存件数と合わせて上限を超える場合は行ごとの検証をせず取り込みを拒否する', () => {
    const result = parseScheduleCsv(csv(`作業A,,2026-12-01,2026-12-10,${NOT_STARTED},,`), TODAY, 99, 99)
    expect(result).toEqual({
      ok: false,
      fileError: t('schedule.csvImport.errors.rowLimitExceeded', { max: 99 }),
      rowErrors: [],
    })
  })

  it('列数が7列でない行はcolumnCountMismatchエラーになる', () => {
    const result = parseScheduleCsv(csv('作業A,補足だけ多い,2026-12-01,2026-12-10'), TODAY, 0, 100)
    expect(result.ok).toBe(false)
    if (result.ok) return
    expect(result.rowErrors).toEqual([
      {
        rowNumber: 2,
        messages: [t('schedule.csvImport.errors.columnCountMismatch', { expected: 7, actual: 4 })],
      },
    ])
  })

  it('状況の表記が既定のラベルと一致しない行はstatusInvalidエラーになる', () => {
    const result = parseScheduleCsv(csv('作業A,,2026-12-01,2026-12-10,謎の状態,,'), TODAY, 0, 100)
    expect(result.ok).toBe(false)
    if (result.ok) return
    expect(result.rowErrors[0].messages).toContain(
      t('schedule.csvImport.errors.statusInvalid', { value: '謎の状態' }),
    )
  })

  it('日付の形式がYYYY-MM-DDでない行はdateFormatInvalidエラーになる', () => {
    const result = parseScheduleCsv(csv(`作業A,,2026/12/01,2026-12-10,${NOT_STARTED},,`), TODAY, 0, 100)
    expect(result.ok).toBe(false)
    if (result.ok) return
    expect(result.rowErrors[0].messages).toContain(
      t('schedule.csvImport.errors.dateFormatInvalid', { column: t('schedule.columns.plannedStartDate') }),
    )
  })

  it('作業項目が空欄の行はサーバーと同じ意味検証（TITLE_REQUIRED）でエラーになる', () => {
    const result = parseScheduleCsv(csv(`,,2026-12-01,2026-12-10,${NOT_STARTED},,`), TODAY, 0, 100)
    expect(result.ok).toBe(false)
    if (result.ok) return
    expect(result.rowErrors[0].messages).toContain(t('schedule.validation.TITLE_REQUIRED'))
  })

  it('1行でも不正であれば他の行が正しくても全件を取り込まない', () => {
    const result = parseScheduleCsv(
      csv(`作業A,,2026-12-01,2026-12-10,${NOT_STARTED},,`, ',,2026-12-01,2026-12-10,謎,,'),
      TODAY,
      0,
      100,
    )
    expect(result.ok).toBe(false)
    if (result.ok) return
    expect(result.rowErrors).toHaveLength(1)
    expect(result.rowErrors[0].rowNumber).toBe(3)
  })

  it('予定開始日・終了日が空欄の行は意味検証で必須チェックがないため取り込み対象になる', () => {
    const result = parseScheduleCsv(csv(`作業A,,,,${NOT_STARTED},,`), TODAY, 0, 100)
    expect(result.ok).toBe(true)
    if (!result.ok) return
    expect(result.rows[0].plannedStartDate).toBe('')
    expect(result.rows[0].plannedEndDate).toBe('')
  })

  it('ダブルクオートで囲んだ作業内容のカンマを1つのフィールドとして取り込む', () => {
    const result = parseScheduleCsv(
      csv(`作業A,"補足,詳細",2026-12-01,2026-12-10,${NOT_STARTED},,`),
      TODAY,
      0,
      100,
    )
    expect(result.ok).toBe(true)
    if (!result.ok) return
    expect(result.rows[0].description).toBe('補足,詳細')
  })
})
