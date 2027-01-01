/** CSVテンプレート配布・取り込みの共通処理（CLAUDE.md DRYの原則。単語帳の一括登録
 * `vocabImportTemplate.ts`、スケジュールのCSV一括登録`scheduleCsvTemplate.ts`/
 * `scheduleCsvParsing.ts`の双方から使う）。Excelでの文字化けを防ぐためのUTF-8 BOMの
 * 付与・除去と、RFC4180のダブルクオートエスケープのみを対象とする。 */
export const UTF8_BOM = '﻿'

/** CSVの1フィールドをダブルクオートで囲み、内部のダブルクオートを`""`にエスケープする。 */
export function quoteCsvField(value: string): string {
  return `"${value.replace(/"/g, '""')}"`
}

/** 先頭のUTF-8 BOMを取り除く（無ければそのまま返す）。 */
export function stripBom(text: string): string {
  return text.startsWith(UTF8_BOM) ? text.slice(UTF8_BOM.length) : text
}

/** BOM除去後のテキストを先頭行（見出し行、行末の`\r`を除く）とそれ以降の本文に分離する。
 * 一括登録のテンプレート読み込み（見出し行を読み飛ばす、`vocabImportTemplate.ts`）・一括
 * エクスポートの統一フォーマット判定（見出し行の内容を比較する、`vocabExport.ts`）の両方が
 * 使う共通処理（CLAUDE.md①DRYの原則）。 */
export function splitHeaderRow(text: string): { headerLine: string; body: string } {
  const withoutBom = stripBom(text)
  const newlineIndex = withoutBom.indexOf('\n')
  if (newlineIndex === -1) {
    return { headerLine: withoutBom.replace(/\r$/, ''), body: '' }
  }
  return {
    headerLine: withoutBom.slice(0, newlineIndex).replace(/\r$/, ''),
    body: withoutBom.slice(newlineIndex + 1),
  }
}

//: CSVインジェクション対策の対象（Excel等が数式として解釈する先頭文字、OWASP CSV
//: Injectionの代表的な緩和策）。先頭の空白・タブを挟んだ`=`等（表計算ソフトが
//: トリムしてから数式と解釈しうるバイパス経路）も対象に含める（xss-reviewerレビューで
//: 検出、2026-12-30）。
const FORMULA_PREFIX_PATTERN = /^\s*[=+\-@]/

/** 値の先頭（空白・タブを挟む場合を含む）が`=`/`+`/`-`/`@`のとき、Excel等が数式として
 * 実行してしまわないよう先頭に`'`を付与する（CSVインジェクション対策、/threat-model
 * Tampering対策）。`'`を値の最初の1文字にすることで、表計算ソフトはセル全体を文字列として
 * 扱う。利用者が自由入力した値をCSVへ書き出す場合にのみ適用する（固定文言の列見出し等には
 * 不要）。 */
export function sanitizeCsvFormulaPrefix(value: string): string {
  return FORMULA_PREFIX_PATTERN.test(value) ? `'${value}` : value
}
