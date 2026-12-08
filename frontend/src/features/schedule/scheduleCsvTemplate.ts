import { t } from '../../locales/t'

/**
 * CSV一括登録（開発Todo_スケジュール・ガントチャート_v1.1）のテンプレート。既定7列
 * （作業項目・作業内容・予定開始日・予定終了日・状況・実績開始日・実績終了日）のみを
 * 対象とする（追加列は対象外、設計確定事項）。列の並びは`scheduleCsvImport.ts`の解析と
 * 必ず一致させる。
 */
export const SCHEDULE_CSV_COLUMN_KEYS = [
  'title',
  'description',
  'plannedStartDate',
  'plannedEndDate',
  'status',
  'actualStartDate',
  'actualEndDate',
] as const

const UTF8_BOM = '﻿'

function quoteCsvField(value: string): string {
  return `"${value.replace(/"/g, '""')}"`
}

/** テンプレートCSVを組み立てる（見出し行のみ、UTF-8 BOM付き）。列見出しは既存の列ラベル
 * （`schedule.columns.*`）をそのまま使う（CODING_RULES.md①DRYの原則、新規文言を増やさない）。 */
export function buildScheduleCsvTemplate(): string {
  const headerLine = SCHEDULE_CSV_COLUMN_KEYS.map((key) =>
    quoteCsvField(t(`schedule.columns.${key}`)),
  ).join(',')
  return `${UTF8_BOM}${headerLine}\r\n`
}
