import { t } from '../../locales/t'
import type { VocabCard } from '../../api/vocab'
import { quoteCsvField, sanitizeCsvFormulaPrefix, splitHeaderRow, UTF8_BOM } from '../../utils/csv'

/** 列見出しは既存のカード入力欄のラベルをそのまま使う（CODING_RULES.md①DRYの原則、新規
 * 文言を増やさない。`vocabImportTemplate.ts`の列見出しと同じ方針）。種類（TERM/SITUATION）が
 * 混在するカード一覧をそのまま書き出すため、種類列を先頭に加えて1レイアウトで両方を表す。 */
function exportColumnLabels(): string[] {
  return [
    t('vocab.deckDetail.cardTypeLabel'),
    t('vocab.deckDetail.termLabel'),
    t('vocab.deckDetail.meaningLabel'),
    t('vocab.deckDetail.aliasesLabel'),
    t('vocab.deckDetail.noteLabel'),
    t('vocab.deckDetail.situationTextLabel'),
    t('vocab.deckDetail.questionTextLabel'),
  ]
}

function cardToRow(card: VocabCard): string[] {
  return [
    t(`vocab.deckDetail.cardTypeOptions.${card.card_type}`),
    card.term,
    card.meaning,
    card.aliases ?? '',
    card.note ?? '',
    card.situation_text ?? '',
    card.question_text ?? '',
  ]
}

/** 単語帳カードのCSVエクスポート（開発Todo_単語帳_v1.0 要件F追補）。UTF-8 BOM付き、
 * 利用者が自由入力した値はCSVインジェクション対策（`sanitizeCsvFormulaPrefix`）を通す。 */
export function buildVocabExportCsv(cards: VocabCard[]): string {
  const headerLine = exportColumnLabels().map(quoteCsvField).join(',')
  const rows = cards.map((card) =>
    cardToRow(card)
      .map((value) => quoteCsvField(sanitizeCsvFormulaPrefix(value)))
      .join(','),
  )
  return `${UTF8_BOM}${[headerLine, ...rows].join('\r\n')}\r\n`
}

/** アップロードされたファイルの見出し行が一括エクスポート（`buildVocabExportCsv`）の見出し行と
 * 完全一致するかどうかを判定する（開発Todo_単語帳_一括操作拡張_v1.0追補、R-224）。一致すれば
 * 種類列付き7列の統一フォーマットとして種類混在のまま取り込める合図となる（一括登録の
 * プレビューAPIへ`card_type: null`を渡す判断に使う、`VocabBulkImportPanel`）。 */
export function isCombinedVocabExportFile(fileText: string): boolean {
  const { headerLine } = splitHeaderRow(fileText)
  return headerLine === exportColumnLabels().map(quoteCsvField).join(',')
}
