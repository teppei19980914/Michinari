type ProgressBarProps = {
  /** 0〜1の比率。範囲外の値は描画前に0〜1へ丸める（上限・下限を超えた表示を防ぐ）。 */
  ratio: number
  /** スクリーンリーダー向けの説明（例: 「全体進捗率 42%」）。 */
  label: string
  className?: string
}

/** 単一の値の進捗を示す細い横棒（dataviz skillの手順: 単純な水平バー、虹色なし、
 * 1系統の色相〈accentトークン〉のみ）。数値は呼び出し側がテキストで併記する
 * （色だけに意味を持たせない）。 */
export function ProgressBar({ ratio, label, className = '' }: ProgressBarProps) {
  const clamped = Math.min(1, Math.max(0, ratio))
  const percent = Math.round(clamped * 100)

  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuenow={percent}
      aria-valuemin={0}
      aria-valuemax={100}
      className={`h-1.5 w-full overflow-hidden rounded-full bg-surface-muted ${className}`}
    >
      <div
        className="h-full rounded-full bg-accent transition-[width]"
        style={{ width: `${percent}%` }}
      />
    </div>
  )
}
