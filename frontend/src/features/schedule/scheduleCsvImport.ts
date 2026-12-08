import { t } from '../../locales/t'
import type { ScheduleItemStatus } from '../../api/schedule'
import { parseCsvRows } from './scheduleCsvParsing'
import { SCHEDULE_CSV_COLUMN_KEYS } from './scheduleCsvTemplate'
import {
  hasScheduleFieldErrors,
  validateScheduleItemFields,
  type ScheduleFieldErrorCode,
} from './scheduleValidation'

const STATUS_VALUES: ScheduleItemStatus[] = ['NOT_STARTED', 'IN_PROGRESS', 'DONE', 'CANCELLED']
const ISO_DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/

export type ScheduleCsvRowInput = {
  title: string
  description: string | null
  plannedStartDate: string
  plannedEndDate: string
  status: ScheduleItemStatus
  actualStartDate: string | null
  actualEndDate: string | null
}

export type ScheduleCsvRowError = { rowNumber: number; messages: string[] }

export type ScheduleCsvParseResult =
  | { ok: true; rows: ScheduleCsvRowInput[] }
  | { ok: false; fileError: string | null; rowErrors: ScheduleCsvRowError[] }

function statusFromLabel(label: string): ScheduleItemStatus | null {
  const trimmed = label.trim()
  return STATUS_VALUES.find((status) => t(`schedule.status.${status}`) === trimmed) ?? null
}

function parseOptionalIsoDate(raw: string): { value: string | null; valid: boolean } {
  const trimmed = raw.trim()
  if (trimmed === '') return { value: null, valid: true }
  return { value: trimmed, valid: ISO_DATE_PATTERN.test(trimmed) }
}

/** `validateScheduleItemFields`（サーバーと同じ検証、6.1）のエラーを表示用の文言に変換する。
 * 1フィールドに複数回同じコードが現れる場合（例: 予定開始日・終了日の両方に
 * PLANNED_RANGE_INVALID）があるため重複を除く。 */
function fieldErrorMessages(row: ScheduleCsvRowInput, today: string): string[] {
  const errors = validateScheduleItemFields(row, today)
  if (!hasScheduleFieldErrors(errors)) return []
  const codes = new Set<ScheduleFieldErrorCode>(
    Object.values(errors).filter((code): code is ScheduleFieldErrorCode => code !== undefined),
  )
  return Array.from(codes).map((code) => t(`schedule.validation.${code}`))
}

function parseRow(
  cells: string[],
  today: string,
): { row: ScheduleCsvRowInput | null; messages: string[] } {
  if (cells.length !== SCHEDULE_CSV_COLUMN_KEYS.length) {
    return {
      row: null,
      messages: [
        t('schedule.csvImport.errors.columnCountMismatch', {
          expected: SCHEDULE_CSV_COLUMN_KEYS.length,
          actual: cells.length,
        }),
      ],
    }
  }

  const [titleRaw, descriptionRaw, plannedStartRaw, plannedEndRaw, statusRaw, actualStartRaw, actualEndRaw] =
    cells
  const messages: string[] = []

  const status = statusFromLabel(statusRaw)
  if (status === null) {
    messages.push(t('schedule.csvImport.errors.statusInvalid', { value: statusRaw.trim() }))
  }

  const plannedStart = parseOptionalIsoDate(plannedStartRaw)
  const plannedEnd = parseOptionalIsoDate(plannedEndRaw)
  const actualStart = parseOptionalIsoDate(actualStartRaw)
  const actualEnd = parseOptionalIsoDate(actualEndRaw)
  const dateChecks: [{ valid: boolean }, string][] = [
    [plannedStart, t('schedule.columns.plannedStartDate')],
    [plannedEnd, t('schedule.columns.plannedEndDate')],
    [actualStart, t('schedule.columns.actualStartDate')],
    [actualEnd, t('schedule.columns.actualEndDate')],
  ]
  for (const [parsed, columnLabel] of dateChecks) {
    if (!parsed.valid) {
      messages.push(t('schedule.csvImport.errors.dateFormatInvalid', { column: columnLabel }))
    }
  }

  if (messages.length > 0) {
    return { row: null, messages }
  }

  const row: ScheduleCsvRowInput = {
    title: titleRaw.trim(),
    description: descriptionRaw.trim() === '' ? null : descriptionRaw,
    plannedStartDate: plannedStart.value ?? '',
    plannedEndDate: plannedEnd.value ?? '',
    status: status as ScheduleItemStatus,
    actualStartDate: actualStart.value,
    actualEndDate: actualEnd.value,
  }

  const semanticMessages = fieldErrorMessages(row, today)
  return semanticMessages.length > 0 ? { row: null, messages: semanticMessages } : { row, messages: [] }
}

/**
 * CSV一括登録の取り込み（開発Todo_スケジュール・ガントチャート_v1.1）。形式（列数・日付・
 * 状況の表記）のエラーと、サーバーと同じ意味検証（`validateScheduleItemFields`、6.1）の
 * エラーを1行ずつまとめて報告する。1行でも不正な場合は全件を取り込まない（設計確定）。
 * バックエンドの変更は不要（既存の一括保存APIをそのまま使う）ため、解析・検証は
 * ここで完結させる。
 */
export function parseScheduleCsv(
  csvText: string,
  today: string,
  existingItemCount: number,
  maxItems: number,
): ScheduleCsvParseResult {
  const dataRows = parseCsvRows(csvText).slice(1)

  if (dataRows.length === 0) {
    return { ok: false, fileError: t('schedule.csvImport.errors.empty'), rowErrors: [] }
  }

  if (existingItemCount + dataRows.length > maxItems) {
    return {
      ok: false,
      fileError: t('schedule.csvImport.errors.rowLimitExceeded', { max: maxItems }),
      rowErrors: [],
    }
  }

  const rows: ScheduleCsvRowInput[] = []
  const rowErrors: ScheduleCsvRowError[] = []
  dataRows.forEach((cells, index) => {
    const { row, messages } = parseRow(cells, today)
    if (row) rows.push(row)
    if (messages.length > 0) rowErrors.push({ rowNumber: index + 2, messages })
  })

  if (rowErrors.length > 0) {
    return { ok: false, fileError: null, rowErrors }
  }
  return { ok: true, rows }
}
