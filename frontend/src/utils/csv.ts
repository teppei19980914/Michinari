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

//: CSVインジェクション対策の対象（Excel等が数式として解釈する先頭文字、OWASP CSV
//: Injectionの代表的な緩和策）。
const FORMULA_PREFIX_PATTERN = /^[=+\-@]/

/** 値の先頭が`=`/`+`/`-`/`@`のとき、Excel等が数式として実行してしまわないよう`'`を
 * 付与する（CSVインジェクション対策、/threat-model Tampering対策）。利用者が自由入力した
 * 値をCSVへ書き出す場合にのみ適用する（固定文言の列見出し等には不要）。 */
export function sanitizeCsvFormulaPrefix(value: string): string {
  return FORMULA_PREFIX_PATTERN.test(value) ? `'${value}` : value
}
