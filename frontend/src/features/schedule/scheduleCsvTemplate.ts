import { t } from '../../locales/t'
import { quoteCsvField, UTF8_BOM } from '../../utils/csv'
import { DEFAULT_COLUMN_KEYS } from './scheduleColumnLayout'

/** テンプレートCSVを組み立てる（見出し行のみ、UTF-8 BOM付き）。既定7列
 * （作業項目・作業内容・予定開始日・予定終了日・状況・実績開始日・実績終了日）のみを
 * 対象とする（追加列は対象外、設計確定事項）。列の並びは`DEFAULT_COLUMN_KEYS`
 * （`scheduleColumnLayout.ts`）を唯一の正として`scheduleCsvImport.ts`の解析と共有する
 * （CODING_RULES.md①DRYの原則、既定7列の並びを複数箇所に直書きしない）。列見出しは
 * 既存の列ラベル（`schedule.columns.*`）をそのまま使う（新規文言を増やさない）。 */
export function buildScheduleCsvTemplate(): string {
  const headerLine = DEFAULT_COLUMN_KEYS.map((key) => quoteCsvField(t(`schedule.columns.${key}`))).join(
    ',',
  )
  return `${UTF8_BOM}${headerLine}\r\n`
}
