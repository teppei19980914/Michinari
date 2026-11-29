import ja from './ja.json'
import en from './en.json'

/**
 * 公開ビューア専用のi18nモジュール（CODING_RULES.md「ロケールキー」）。frontend/src/locales/t.ts
 * と同じ考え方（キー解決・単数複数分岐・{{var}}置換）だが、公開ビューアはpublish_serverとは
 * 別デプロイ単位の別npmプロジェクトであり、frontend側のja.json（本アプリに無関係な数百の
 * キーを含む）を取り込むとビルドが無駄に肥大化するため、意図的に本ファイルへ複製している
 * （frontend/src/locales/t.tsの約100行の汎用ロジックのみの複製であり、業務ロジックの重複では
 * ないと判断。CODING_RULES.md DRYの原則の対象は「処理」の重複であり、本件は独立デプロイを
 * 優先した設計判断）。
 */

export type Locale = 'ja' | 'en'

const MESSAGES: Record<Locale, unknown> = { ja, en }

let currentLocale: Locale = 'ja'

export function setLocale(locale: Locale): void {
  currentLocale = locale
}

export function getLocale(): Locale {
  return currentLocale
}

export function isLocale(value: string): value is Locale {
  return value === 'ja' || value === 'en'
}

type PluralValue = { one?: string; other: string }

function isPluralValue(value: unknown): value is PluralValue {
  return (
    typeof value === 'object' &&
    value !== null &&
    typeof (value as Record<string, unknown>).other === 'string'
  )
}

function resolveCount(vars: Record<string, string | number> | undefined): string | number | undefined {
  if (vars === undefined) {
    return undefined
  }
  if ('count' in vars) {
    return vars.count
  }
  const values = Object.values(vars)
  return values.length === 1 ? values[0] : undefined
}

/** ドット区切りキーでロケール文言を取得する（CODING_RULES.md「ロケールキー」）。 */
export function t(key: string, vars?: Record<string, string | number>): string {
  const value = key
    .split('.')
    .reduce<unknown>(
      (node, part) => (typeof node === 'object' && node !== null ? (node as Record<string, unknown>)[part] : undefined),
      MESSAGES[currentLocale],
    )

  let text: string
  if (typeof value === 'string') {
    text = value
  } else if (isPluralValue(value)) {
    const isSingular = Number(resolveCount(vars)) === 1
    text = isSingular && typeof value.one === 'string' ? value.one : value.other
  } else {
    return key
  }

  if (!vars) {
    return text
  }
  return Object.entries(vars).reduce(
    (acc, [name, replacement]) => acc.replaceAll(`{{${name}}}`, String(replacement)),
    text,
  )
}
