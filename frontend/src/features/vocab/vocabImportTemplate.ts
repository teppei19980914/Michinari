import { t } from '../../locales/t'
import type { VocabCardType } from '../../api/vocab'

//: Excelでの文字化けを防ぐためのUTF-8 BOM（開発Todo_単語登録画面UI刷新_v1.0 D-04）。
const UTF8_BOM = '﻿'

function templateColumnLabels(cardType: VocabCardType): string[] {
  return cardType === 'TERM'
    ? [
        t('vocab.deckDetail.termLabel'),
        t('vocab.deckDetail.meaningLabel'),
        t('vocab.deckDetail.aliasesLabel'),
        t('vocab.deckDetail.noteLabel'),
      ]
    : [
        t('vocab.deckDetail.headingLabel'),
        t('vocab.deckDetail.situationTextLabel'),
        t('vocab.deckDetail.questionTextLabel'),
        t('vocab.deckDetail.bestActionLabel'),
        t('vocab.deckDetail.explanationLabel'),
      ]
}

/** 一括登録のテンプレートCSVを組み立てる（見出し行のみ、UTF-8 BOM付き）。列見出しは既存の
 * カード入力欄のラベルをそのまま使う（CODING_RULES.md①DRYの原則、新規文言を増やさない）。 */
export function buildVocabImportTemplateCsv(cardType: VocabCardType): string {
  const headerLine = templateColumnLabels(cardType)
    .map((label) => `"${label.replace(/"/g, '""')}"`)
    .join(',')
  return `${UTF8_BOM}${headerLine}\r\n`
}

/** アップロードされたテンプレートファイルの1行目（見出し行）を読み飛ばす。サーバーの
 * 一括登録解析（`csv`モジュール、タブ/カンマ自動判定）はそのまま流用するため、
 * ここでは見出し行の除去だけを行う（開発Todo_単語登録画面UI刷新_v1.0 D-02）。 */
export function stripVocabImportHeaderRow(fileText: string): string {
  const withoutBom = fileText.startsWith(UTF8_BOM) ? fileText.slice(UTF8_BOM.length) : fileText
  const newlineIndex = withoutBom.indexOf('\n')
  return newlineIndex === -1 ? '' : withoutBom.slice(newlineIndex + 1)
}
