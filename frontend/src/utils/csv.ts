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
