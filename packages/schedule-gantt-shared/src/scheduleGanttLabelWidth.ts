/**
 * ガントの作業項目名ラベル列の幅（rem）を、登録されている項目名の最大文字数から算出する
 * （開発Todo・利用者指摘：固定幅だと長い項目名が見切れる）。列幅そのものは利用者による
 * ドラッグ等の手動変更の対象にはしない（既存のD-15方針は維持）が、表示のたびに内容へ
 * 追従して自動で広げる。
 *
 * 等幅フォントを前提にせず、文字ごとに全角相当（CJK等）か半角相当（ASCII等）かで
 * 想定幅を変える簡易な近似（Canvas計測は使わない。SSRや単体テストでも同じ結果になる
 * 必要があるため）。
 */

//: 全角相当の文字（ひらがな・カタカナ・漢字・全角記号等）1文字あたりの想定幅。
const WIDE_CHAR_WIDTH_REM = 1.0
//: 半角相当の文字（英数字・半角記号）1文字あたりの想定幅。
const NARROW_CHAR_WIDTH_REM = 0.55
//: 文字幅の合計に加える余白（セルのpadding・truncateの安全マージン）。
const LABEL_PADDING_REM = 1.5
//: 呼び出し側がminRem/maxRemを省略した場合の既定値。
const DEFAULT_MIN_LABEL_WIDTH_REM = 8
const DEFAULT_MAX_LABEL_WIDTH_REM = 20

function isWideChar(char: string): boolean {
  // `for...of`で1文字ずつ取り出した非空の部分文字列のみを渡すため、codePointAtは常に
  // 値を持つ（`??`等の防御分岐は不要、カバレッジを無駄に下げないための非nullアサーション）。
  const code = char.codePointAt(0) as number
  return (
    (code >= 0x1100 && code <= 0x115f) || // ハングル字母
    (code >= 0x2e80 && code <= 0xa4cf) || // CJK部首・仮名・CJK統合漢字 等
    (code >= 0xac00 && code <= 0xd7a3) || // ハングル音節
    (code >= 0xf900 && code <= 0xfaff) || // CJK互換漢字
    (code >= 0xff00 && code <= 0xff60) // 全角英数記号
  )
}

/** 1つの文字列の想定表示幅（rem、余白を含まない）。 */
export function estimateTextWidthRem(text: string): number {
  let widthRem = 0
  for (const char of text) {
    widthRem += isWideChar(char) ? WIDE_CHAR_WIDTH_REM : NARROW_CHAR_WIDTH_REM
  }
  return widthRem
}

/**
 * 複数の項目名のうち最長の想定幅に余白を足し、下限・上限（rem）でクランプした列幅を返す。
 * `minRem`未満にはならない（既存の固定幅との後方互換、項目名が短い間は見た目が変わらない）。
 */
export function computeLabelColumnWidthRem(
  titles: readonly string[],
  options?: { minRem?: number; maxRem?: number },
): number {
  const minRem = options?.minRem ?? DEFAULT_MIN_LABEL_WIDTH_REM
  const maxRem = options?.maxRem ?? Math.max(minRem, DEFAULT_MAX_LABEL_WIDTH_REM)
  const longestTextWidthRem = titles.reduce(
    (max, title) => Math.max(max, estimateTextWidthRem(title)),
    0,
  )
  return Math.min(maxRem, Math.max(minRem, longestTextWidthRem + LABEL_PADDING_REM))
}
