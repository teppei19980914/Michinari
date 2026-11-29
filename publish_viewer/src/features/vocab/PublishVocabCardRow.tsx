import type { VocabCard } from '../../api/view'
import { t } from '../../locales/t'

/** 単語帳カード1件の表示専用行（単位3、D-06）。既存`VocabCardList.tsx`はCRUD・一括登録・
 * 出題判定と密結合のため再利用せず、`card_type`分岐のみを新規に最小実装する
 * （既存と同じ対応：TERM＝term/meaning、SITUATION＝term/situation_text）。 */
export function PublishVocabCardRow({ card }: { card: VocabCard }) {
  const isTerm = card.card_type === 'TERM'
  const bodyText = isTerm ? card.meaning : card.situation_text
  return (
    <li className="flex flex-col gap-1 border-b border-border py-3">
      <div className="flex items-center gap-2">
        <span className="rounded border border-border-strong px-1.5 py-0.5 text-xs text-text-muted">
          {isTerm ? t('vocab.cardTypeTerm') : t('vocab.cardTypeSituation')}
        </span>
        <span className="text-sm font-semibold text-text-primary">{card.term}</span>
      </div>
      <p className="text-sm text-text-secondary">{bodyText}</p>
    </li>
  )
}
