/**
 * CSV一括登録（開発Todo_スケジュール・ガントチャート_v1.1）の最小限のCSV行分割。
 * サーバー経由なしでブラウザ内だけで解析するため、ダブルクオートによるカンマ・改行の
 * エスケープ（RFC4180）のみに対応した自前実装とする（単語帳の一括登録と同様、サーバー側
 * 解析に頼らない方針のため新規の外部依存を追加しない。CODING_RULES.md①DRYの原則）。
 */
export function parseCsvRows(text: string): string[][] {
  const withoutBom = text.startsWith('﻿') ? text.slice(1) : text
  const rows: string[][] = []
  let row: string[] = []
  let field = ''
  let inQuotes = false
  let i = 0

  while (i < withoutBom.length) {
    const char = withoutBom[i]

    if (inQuotes) {
      if (char === '"' && withoutBom[i + 1] === '"') {
        field += '"'
        i += 2
        continue
      }
      if (char === '"') {
        inQuotes = false
        i += 1
        continue
      }
      field += char
      i += 1
      continue
    }

    if (char === '"') {
      inQuotes = true
      i += 1
    } else if (char === ',') {
      row.push(field)
      field = ''
      i += 1
    } else if (char === '\r') {
      i += 1
    } else if (char === '\n') {
      row.push(field)
      rows.push(row)
      row = []
      field = ''
      i += 1
    } else {
      field += char
      i += 1
    }
  }
  if (field !== '' || row.length > 0) {
    row.push(field)
    rows.push(row)
  }

  return rows.filter((cells) => !(cells.length === 1 && cells[0].trim() === ''))
}
