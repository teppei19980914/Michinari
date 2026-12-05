import { useState } from 'react'
import { t } from '../../locales/t'
import { Card } from '../../components/Card'
import { Button } from '../../components/Button'
import { VocabCardForm } from './VocabCardList'

/** 単語帳タブの画面最上部に置く、1件ずつの手動登録UI（開発Todo_単語登録画面UI刷新_v1.0
 * D-01）。フォーム本体は`VocabCardList`内の編集行と共有する`VocabCardForm`をそのまま使う
 * （CODING_RULES.md①DRYの原則）。 */
export function VocabCardAddPanel({ deckId }: { deckId: number }) {
  const [open, setOpen] = useState(false)

  if (!open) {
    return (
      <Button variant="secondary" onClick={() => setOpen(true)}>
        {t('vocab.deckDetail.addCardTitle')}
      </Button>
    )
  }

  return (
    <Card>
      <VocabCardForm deckId={deckId} onDone={() => setOpen(false)} />
    </Card>
  )
}
