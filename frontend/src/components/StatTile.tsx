import type { ReactNode } from 'react'

type StatTileProps = {
  label: string
  /** 大きく表示する値（例: "7日"、"42%"）。文字列はゼロハードコーディング
   * （CLAUDE.md）に従い呼び出し側で`t()`経由の文言・数値から組み立てる。 */
  value: string
  /** `ProgressBar`等、値の下に添える補足表示（任意）。 */
  children?: ReactNode
}

/** ラベル＋大きな数値のKPIタイル（dataviz skill: 単一の値は棒グラフ化よりhero numberの
 * 方が読みやすい場合がある）。状態色（警告・危険）を使う場合は呼び出し側がラベル・
 * アイコンを併記すること（色だけに意味を持たせない、dataviz非交渉事項）。 */
export function StatTile({ label, value, children }: StatTileProps) {
  return (
    <div className="flex flex-col gap-1">
      <dt className="text-xs text-text-faint">{label}</dt>
      <dd className="text-2xl font-semibold text-text-primary">{value}</dd>
      {children}
    </div>
  )
}
