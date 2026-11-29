/** 全画面の `t('a.b.c')` 呼び出し（リテラルキーのみ）が `ja.json` 上で文字列として解決できることを
 * 横断的に固定する（frontend/src/locales/localeKeyUsage.test.tsと同じ考え方・同じ実装。
 * 汎用的な走査ロジックのみで業務ロジックを含まないため、独立デプロイの公開ビューア側にも
 * そのまま複製している）。 */
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative } from 'node:path'
import { describe, expect, it } from 'vitest'
import en from './en.json'
import ja from './ja.json'

const SRC_DIR = join(__dirname, '..')
const LITERAL_KEY_CALL = /\bt\(\s*(['"])([a-zA-Z0-9_.]+)\1/g

const LOCALES: Record<string, unknown> = { ja, en }

function collectSourceFiles(dir: string): string[] {
  const files: string[] = []
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry)
    const stat = statSync(full)
    if (stat.isDirectory()) {
      files.push(...collectSourceFiles(full))
      continue
    }
    if (/\.(ts|tsx)$/.test(entry) && !entry.endsWith('.test.ts') && !entry.endsWith('.test.tsx')) {
      files.push(full)
    }
  }
  return files
}

function isResolvable(messages: unknown, key: string): boolean {
  const value = key
    .split('.')
    .reduce<unknown>(
      (node, part) => (typeof node === 'object' && node !== null ? (node as Record<string, unknown>)[part] : undefined),
      messages,
    )
  if (typeof value === 'string') {
    return true
  }
  return (
    typeof value === 'object' &&
    value !== null &&
    typeof (value as Record<string, unknown>).other === 'string'
  )
}

describe('t()のリテラルキー呼び出しが全ロケールで解決できること', () => {
  it.each(Object.entries(LOCALES))('本番コード中の全 t(\'...\') 呼び出しが%sで解決できる', (_locale, messages) => {
    const unresolved: string[] = []
    for (const file of collectSourceFiles(SRC_DIR)) {
      if (relative(SRC_DIR, file).startsWith(join('locales'))) continue
      const content = readFileSync(file, 'utf8')
      for (const match of content.matchAll(LITERAL_KEY_CALL)) {
        const key = match[2]
        if (!isResolvable(messages, key)) {
          unresolved.push(`${relative(SRC_DIR, file)}: ${key}`)
        }
      }
    }
    expect(unresolved).toEqual([])
  })
})
