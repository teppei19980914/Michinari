import { describe, expect, it } from 'vitest'
import { t } from '../../locales/t'
import type { VocabCard } from '../../api/vocab'
import { buildVocabExportCsv, isCombinedVocabExportFile } from './vocabExport'

function makeCard(overrides: Partial<VocabCard> = {}): VocabCard {
  return {
    id: 1,
    deck_id: 1,
    card_type: 'TERM',
    term: '用語A',
    meaning: '意味A',
    aliases: null,
    note: null,
    situation_text: null,
    question_text: null,
    is_checked: false,
    display_order: 0,
    correct_count: 0,
    incorrect_count: 0,
    accuracy_percent: null,
    consecutive_incorrect: 0,
    last_answered_at: null,
    is_mastered: false,
    ...overrides,
  }
}

const COMBINED_HEADER_LINE = [
  t('vocab.deckDetail.cardTypeLabel'),
  t('vocab.deckDetail.termLabel'),
  t('vocab.deckDetail.meaningLabel'),
  t('vocab.deckDetail.aliasesLabel'),
  t('vocab.deckDetail.noteLabel'),
  t('vocab.deckDetail.situationTextLabel'),
  t('vocab.deckDetail.questionTextLabel'),
]
  .map((label) => `"${label}"`)
  .join(',')

describe('buildVocabExportCsv', () => {
  it('writes a 7-column header with a UTF-8 BOM', () => {
    const csv = buildVocabExportCsv([])

    const firstBytes = new TextEncoder().encode(csv).slice(0, 3)
    expect(Array.from(firstBytes)).toEqual([0xef, 0xbb, 0xbf])
    expect(csv).toBe(`\uFEFF${COMBINED_HEADER_LINE}\r\n`)
  })

  it('writes a TERM card row with the type label and empty situation columns', () => {
    const card = makeCard({ term: '用語1', meaning: '意味1', aliases: '別名1\n別名2', note: '補足1' })

    const csv = buildVocabExportCsv([card])

    expect(csv).toBe(
      `\uFEFF${COMBINED_HEADER_LINE}\r\n"${t(
        'vocab.deckDetail.cardTypeOptions.TERM',
      )}","用語1","意味1","別名1\n別名2","補足1","",""\r\n`,
    )
  })

  it('writes a SITUATION card row with the type label and no aliases column content', () => {
    const card = makeCard({
      card_type: 'SITUATION',
      term: '見出し1',
      meaning: '最善の対応1',
      note: '解説1',
      situation_text: '状況1',
      question_text: '問い1',
    })

    const csv = buildVocabExportCsv([card])

    expect(csv).toBe(
      `\uFEFF${COMBINED_HEADER_LINE}\r\n"${t(
        'vocab.deckDetail.cardTypeOptions.SITUATION',
      )}","見出し1","最善の対応1","","解説1","状況1","問い1"\r\n`,
    )
  })

  it('prefixes a value that starts with a formula character (CSV injection defense)', () => {
    const card = makeCard({ term: '=cmd', meaning: '+1', note: '-1' })

    const csv = buildVocabExportCsv([card])

    expect(csv).toContain("\"'=cmd\"")
    expect(csv).toContain("\"'+1\"")
    expect(csv).toContain("\"'-1\"")
  })
})

describe('isCombinedVocabExportFile', () => {
  it('returns true for a file whose header matches the combined export header exactly', () => {
    const fileText = `\uFEFF${COMBINED_HEADER_LINE}\r\n"${t(
      'vocab.deckDetail.cardTypeOptions.TERM',
    )}","用語1","意味1","","","",""\r\n`

    expect(isCombinedVocabExportFile(fileText)).toBe(true)
  })

  it('returns true even without a BOM', () => {
    const fileText = `${COMBINED_HEADER_LINE}\n用語1,意味1\n`

    expect(isCombinedVocabExportFile(fileText)).toBe(true)
  })

  it('returns false for a single-type (TERM) template header', () => {
    const fileText = `\uFEFF"${t('vocab.deckDetail.termLabel')}","${t(
      'vocab.deckDetail.meaningLabel',
    )}","${t('vocab.deckDetail.aliasesLabel')}","${t('vocab.deckDetail.noteLabel')}"\r\n用語1,意味1\r\n`

    expect(isCombinedVocabExportFile(fileText)).toBe(false)
  })

  it('returns true for a header-only file (the header alone is the detection signal)', () => {
    expect(isCombinedVocabExportFile(`\uFEFF${COMBINED_HEADER_LINE}`)).toBe(true)
  })

  it('round-trips: a file built by buildVocabExportCsv is detected as combined', () => {
    const csv = buildVocabExportCsv([makeCard()])

    expect(isCombinedVocabExportFile(csv)).toBe(true)
  })
})
