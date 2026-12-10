import { stripBom } from '../../utils/csv'

/**
 * CSV一括登録（開発Todo_スケジュール・ガントチャート_v1.1）の最小限のCSV行分割。新規
 * バックエンドAPIを追加しない設計（設計確定事項）のため、ブラウザ内だけで解析する必要が
 * あり、ダブルクオートによるカンマ・改行のエスケープ（RFC4180）のみに対応した自前実装と
 * する（単語帳の一括登録はサーバー側のPythonの`csv`モジュールに解析を委ねており方針が
 * 異なる。外部ライブラリは追加せず、既定7列のみという範囲の狭さに見合う最小実装とする）。
 */
export function parseCsvRows(text: string): string[][] {
  const withoutBom = stripBom(text)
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
