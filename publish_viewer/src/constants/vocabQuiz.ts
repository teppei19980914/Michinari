/** Web版問題集の絞り込みキー（開発Todo_Web版問題集・ガント充実_v1.0 U1）。
 * ローカル版`frontend/src/features/vocab/vocabCardFilters.ts`の`VOCAB_CARD_FILTER_KEYS`/
 * `VOCAB_CARD_TYPE_KEYS`と同じ値を、別リポジトリ配置（publish_viewer）のため複製する
 * （D-4と同じ理由。値を変える場合は両方を更新する）。表示文言は`quiz.filterOptions.*`/
 * `quiz.cardTypeOptions.*`（`t()`経由）で解決する。 */
export const VOCAB_CARD_FILTER_KEYS = [
  'ALL',
  'CHECKED',
  'EVER_WRONG',
  'CONSECUTIVE_WRONG',
  'WEAK',
  'UNANSWERED',
  'UNMASTERED',
] as const

export type VocabCardFilterKey = (typeof VOCAB_CARD_FILTER_KEYS)[number]

export const VOCAB_CARD_TYPE_KEYS = ['ALL', 'TERM', 'SITUATION'] as const

export type VocabCardTypeKey = (typeof VOCAB_CARD_TYPE_KEYS)[number]
