import { describe, expect, it } from 'vitest'
import { t } from '../../locales/t'
import { buildVocabImportTemplateCsv, stripVocabImportHeaderRow } from './vocabImportTemplate'

describe('buildVocabImportTemplateCsv', () => {
  it('builds a TERM header row with a UTF-8 BOM', () => {
    const csv = buildVocabImportTemplateCsv('TERM')

    expect(csv.startsWith('﻿')).toBe(true)
    expect(csv).toBe(
      `﻿"${t('vocab.deckDetail.termLabel')}","${t('vocab.deckDetail.meaningLabel')}","${t(
        'vocab.deckDetail.aliasesLabel',
      )}","${t('vocab.deckDetail.noteLabel')}"\r\n`,
    )
  })

  it('builds a SITUATION header row with 5 columns', () => {
    const csv = buildVocabImportTemplateCsv('SITUATION')

    expect(csv).toBe(
      `﻿"${t('vocab.deckDetail.headingLabel')}","${t(
        'vocab.deckDetail.situationTextLabel',
      )}","${t('vocab.deckDetail.questionTextLabel')}","${t(
        'vocab.deckDetail.bestActionLabel',
      )}","${t('vocab.deckDetail.explanationLabel')}"\r\n`,
    )
  })
})

describe('stripVocabImportHeaderRow', () => {
  it('drops the BOM and the first (header) line', () => {
    const fileText = '﻿"用語","意味"\r\nアジャイル,反復的な開発手法\r\nスコープ,範囲\r\n'

    expect(stripVocabImportHeaderRow(fileText)).toBe('アジャイル,反復的な開発手法\r\nスコープ,範囲\r\n')
  })

  it('returns an empty string when the file has only a header row', () => {
    expect(stripVocabImportHeaderRow('﻿"用語","意味"')).toBe('')
  })

  it('works without a BOM too', () => {
    expect(stripVocabImportHeaderRow('用語,意味\nA,B\n')).toBe('A,B\n')
  })
})
