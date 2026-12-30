import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { t } from '../../locales/t'
import { Card } from '../../components/Card'
import { Button } from '../../components/Button'
import { Input } from '../../components/Input'
import { Textarea } from '../../components/Textarea'
import { ExpandableText } from '../../components/ExpandableText'
import { useToast } from '../../components/toastContext'
import { apiErrorMessage } from '../../api/client'
import {
  bulkDeleteVocabCards,
  checkVocabCard,
  createVocabCard,
  deleteVocabCard,
  getVocabCards,
  updateVocabCard,
  type VocabCard,
  type VocabCardType,
} from '../../api/vocab'
import { QUERY_KEYS } from '../../constants/queryKeys'
import { downloadBlob } from '../../utils/downloadBlob'
import { CardTypeFilterSelect } from './CardTypeFilterSelect'
import { buildVocabExportCsv } from './vocabExport'
import {
  VOCAB_CARD_FILTER_KEYS,
  VOCAB_CARD_TYPES_WITHOUT_ALL,
  type VocabCardFilterKey,
  type VocabCardTypeKey,
} from './vocabCardFilters'

const SORTS = ['REGISTERED', 'ACCURACY_ASC', 'INCORRECT_COUNT_DESC', 'CONSECUTIVE_WRONG_DESC'] as const

function formatAccuracy(accuracyPercent: number | null): string {
  return accuracyPercent === null ? '—' : `${Math.round(accuracyPercent)}%`
}

type VocabCardFormFieldsProps = {
  term: string
  setTerm: (value: string) => void
  meaning: string
  setMeaning: (value: string) => void
  note: string
  setNote: (value: string) => void
}

/** 用語カードの入力欄（用語・意味・別名・補足、開発Todo_単語帳_v1.0 要件A〜D）。
 * `VocabCardForm`を100行以内に保つための分離（CODING_RULES.md「保守性」）。 */
function TermCardFields({
  term,
  setTerm,
  meaning,
  setMeaning,
  aliases,
  setAliases,
  note,
  setNote,
}: VocabCardFormFieldsProps & { aliases: string; setAliases: (value: string) => void }) {
  return (
    <>
      <label className="flex flex-col gap-1 text-sm text-text-secondary">
        {t('vocab.deckDetail.termLabel')}
        <Input value={term} onChange={(e) => setTerm(e.target.value)} required />
      </label>
      <label className="flex flex-col gap-1 text-sm text-text-secondary">
        {t('vocab.deckDetail.meaningLabel')}
        <Textarea value={meaning} onChange={(e) => setMeaning(e.target.value)} rows={2} required />
      </label>
      <label className="flex flex-col gap-1 text-sm text-text-secondary">
        {t('vocab.deckDetail.aliasesLabel')}
        <Textarea
          value={aliases}
          onChange={(e) => setAliases(e.target.value)}
          rows={2}
          placeholder={t('vocab.deckDetail.aliasesHint')}
        />
      </label>
      <label className="flex flex-col gap-1 text-sm text-text-secondary">
        {t('vocab.deckDetail.noteLabel')}
        <Textarea value={note} onChange={(e) => setNote(e.target.value)} rows={2} />
      </label>
    </>
  )
}

/** シチュエーションカードの入力欄（見出し・状況・問い・最善の対応・解説、開発Todo_単語帳_v1.0
 * 要件F F-U1）。`VocabCardForm`を100行以内に保つための分離。 */
function SituationCardFields({
  term,
  setTerm,
  meaning,
  setMeaning,
  note,
  setNote,
  situationText,
  setSituationText,
  questionText,
  setQuestionText,
}: VocabCardFormFieldsProps & {
  situationText: string
  setSituationText: (value: string) => void
  questionText: string
  setQuestionText: (value: string) => void
}) {
  return (
    <>
      <label className="flex flex-col gap-1 text-sm text-text-secondary">
        {t('vocab.deckDetail.headingLabel')}
        <Input value={term} onChange={(e) => setTerm(e.target.value)} required />
      </label>
      <label className="flex flex-col gap-1 text-sm text-text-secondary">
        {t('vocab.deckDetail.situationTextLabel')}
        <Textarea
          value={situationText}
          onChange={(e) => setSituationText(e.target.value)}
          rows={4}
          required
        />
      </label>
      <label className="flex flex-col gap-1 text-sm text-text-secondary">
        {t('vocab.deckDetail.questionTextLabel')}
        <Textarea
          value={questionText}
          onChange={(e) => setQuestionText(e.target.value)}
          rows={2}
          placeholder={t('vocab.deckDetail.questionTextHint')}
        />
      </label>
      <label className="flex flex-col gap-1 text-sm text-text-secondary">
        {t('vocab.deckDetail.bestActionLabel')}
        <Textarea value={meaning} onChange={(e) => setMeaning(e.target.value)} rows={2} required />
      </label>
      <label className="flex flex-col gap-1 text-sm text-text-secondary">
        {t('vocab.deckDetail.explanationLabel')}
        <Textarea value={note} onChange={(e) => setNote(e.target.value)} rows={3} />
      </label>
    </>
  )
}

/** 「カードの種類」欄。既存カードは種類を変更できないため固定表示にする（F-D2）。
 * `VocabCardForm`を100行以内に保つための分割（CODING_RULES.md「保守性（複雑度）」）。 */
function VocabCardTypeField({
  card,
  cardType,
  setCardType,
}: {
  card?: VocabCard
  cardType: VocabCardType
  setCardType: (value: VocabCardType) => void
}) {
  if (card) {
    return (
      <p className="text-xs text-text-faint">
        {t('vocab.deckDetail.cardTypeLabel')}:{' '}
        {t(`vocab.deckDetail.cardTypeOptions.${card.card_type}`)}（
        {t('vocab.deckDetail.cardTypeFixedNotice')}）
      </p>
    )
  }
  return (
    <label className="flex flex-col gap-1 text-sm text-text-secondary">
      {t('vocab.deckDetail.cardTypeLabel')}
      <select
        className="rounded-md border border-border-strong px-3 py-2 text-sm"
        value={cardType}
        onChange={(e) => setCardType(e.target.value as VocabCardType)}
      >
        {VOCAB_CARD_TYPES_WITHOUT_ALL.map((key) => (
          <option key={key} value={key}>
            {t(`vocab.deckDetail.cardTypeOptions.${key}`)}
          </option>
        ))}
      </select>
    </label>
  )
}

/** 追加・編集フォーム（開発Todo_単語帳_v1.0 要件F）。種類は追加時にだけ選べる
 * （既存カードの種類は不変、F-D2。編集フォームは項目構成が種類ごとに異なる）。画面最上部の
 * 手動追加UI（`VocabCardAddPanel`）とカード一覧の編集行の両方から使うため export する
 * （CODING_RULES.md①DRYの原則、開発Todo_単語登録画面UI刷新_v1.0 D-01）。 */
export function VocabCardForm({
  deckId,
  card,
  onDone,
}: {
  deckId: number
  card?: VocabCard
  onDone: () => void
}) {
  const queryClient = useQueryClient()
  const { showApiError } = useToast()
  const [cardType, setCardType] = useState<VocabCardType>(card?.card_type ?? 'TERM')
  const [term, setTerm] = useState(card?.term ?? '')
  const [meaning, setMeaning] = useState(card?.meaning ?? '')
  const [aliases, setAliases] = useState(card?.aliases ?? '')
  const [note, setNote] = useState(card?.note ?? '')
  const [situationText, setSituationText] = useState(card?.situation_text ?? '')
  const [questionText, setQuestionText] = useState(card?.question_text ?? '')

  const mutation = useMutation({
    mutationFn: () => {
      const common = { term, meaning, note: note || null }
      const payload =
        cardType === 'TERM'
          ? { ...common, aliases: aliases || null }
          : { ...common, situation_text: situationText, question_text: questionText || null }
      return card
        ? updateVocabCard(card.id, payload)
        : createVocabCard(deckId, { ...payload, card_type: cardType })
    },
    meta: { overlay: 'saving' },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.vocabCards(deckId) })
      onDone()
    },
    onError: showApiError,
  })

  return (
    <form
      className="flex flex-col gap-3"
      onSubmit={(event) => {
        event.preventDefault()
        mutation.mutate()
      }}
    >
      <VocabCardTypeField card={card} cardType={cardType} setCardType={setCardType} />

      {cardType === 'TERM' ? (
        <TermCardFields
          term={term}
          setTerm={setTerm}
          meaning={meaning}
          setMeaning={setMeaning}
          aliases={aliases}
          setAliases={setAliases}
          note={note}
          setNote={setNote}
        />
      ) : (
        <SituationCardFields
          term={term}
          setTerm={setTerm}
          meaning={meaning}
          setMeaning={setMeaning}
          note={note}
          setNote={setNote}
          situationText={situationText}
          setSituationText={setSituationText}
          questionText={questionText}
          setQuestionText={setQuestionText}
        />
      )}

      <div className="flex justify-end gap-2">
        <Button type="button" variant="secondary" onClick={onDone}>
          {t('common.action.cancel')}
        </Button>
        <Button type="submit" disabled={mutation.isPending}>
          {t('common.action.save')}
        </Button>
      </div>
    </form>
  )
}

function VocabCardRow({
  deckId,
  card,
  isSelected,
  onToggleSelect,
}: {
  deckId: number
  card: VocabCard
  isSelected: boolean
  onToggleSelect: (checked: boolean) => void
}) {
  const queryClient = useQueryClient()
  const { showApiError } = useToast()
  const [editing, setEditing] = useState(false)

  const invalidate = () => queryClient.invalidateQueries({ queryKey: QUERY_KEYS.vocabCards(deckId) })

  const checkMutation = useMutation({
    mutationFn: (isChecked: boolean) => checkVocabCard(card.id, isChecked),
    onSuccess: invalidate,
    onError: showApiError,
  })
  const deleteMutation = useMutation({
    mutationFn: () => deleteVocabCard(card.id),
    meta: { overlay: 'deleting' },
    onSuccess: invalidate,
    onError: showApiError,
  })

  if (editing) {
    return (
      <Card>
        <VocabCardForm deckId={deckId} card={card} onDone={() => setEditing(false)} />
      </Card>
    )
  }

  return (
    <Card className="flex items-start justify-between gap-3">
      <label className="mt-1 flex items-center">
        <input
          type="checkbox"
          checked={isSelected}
          onChange={(e) => onToggleSelect(e.target.checked)}
          aria-label={t('vocab.deckDetail.selectLabel')}
        />
      </label>
      <label className="mt-1 flex items-center">
        <input
          type="checkbox"
          checked={card.is_checked}
          onChange={(e) => checkMutation.mutate(e.target.checked)}
          aria-label={t('vocab.deckDetail.checkedLabel')}
        />
      </label>
      <div className="flex-1">
        <p className="flex items-center gap-2 text-sm font-medium text-text-primary">
          <span className="rounded-full bg-surface-muted px-2 py-0.5 text-xs text-text-faint">
            {t(`vocab.deckDetail.cardTypeOptions.${card.card_type}`)}
          </span>
          {card.term}
          {card.is_mastered && (
            <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-xs font-medium text-emerald-800">
              {t('vocab.deckDetail.masteredBadge')}
            </span>
          )}
        </p>
        <ExpandableText
          text={card.card_type === 'TERM' ? card.meaning : card.situation_text}
          className="text-sm text-text-secondary"
        />
        <p className="mt-1 text-xs text-text-faint">
          {t('vocab.deckDetail.statsLine', {
            correct: card.correct_count,
            incorrect: card.incorrect_count,
            accuracy: formatAccuracy(card.accuracy_percent),
            streak: card.consecutive_incorrect,
          })}
        </p>
      </div>
      <div className="flex gap-2">
        <Button variant="secondary" onClick={() => setEditing(true)}>
          {t('common.action.edit')}
        </Button>
        <Button
          variant="secondary"
          onClick={() => {
            if (window.confirm(t('common.confirmDelete'))) {
              deleteMutation.mutate()
            }
          }}
        >
          {t('common.action.delete')}
        </Button>
      </div>
    </Card>
  )
}

/** 全選択・選択件数・一括削除/一括エクスポートの操作列（開発Todo_単語帳_v1.0 要件F追補）。
 * 全選択はその時点で表示中（絞り込み適用後）のカードのみを対象にする。親を100行以内に
 * 保つための分割（CODING_RULES.md「保守性（複雑度）」）。 */
function VocabBulkActionsBar({
  allSelected,
  selectedCount,
  hasCards,
  onToggleSelectAll,
  onDeleteRequested,
  onExport,
}: {
  allSelected: boolean
  selectedCount: number
  hasCards: boolean
  onToggleSelectAll: (checked: boolean) => void
  onDeleteRequested: () => void
  onExport: () => void
}) {
  return (
    <div className="flex flex-wrap items-center gap-3">
      <label className="flex items-center gap-2 text-sm text-text-secondary">
        <input
          type="checkbox"
          checked={allSelected}
          disabled={!hasCards}
          onChange={(e) => onToggleSelectAll(e.target.checked)}
        />
        {t('vocab.deckDetail.selectAllLabel')}
      </label>
      {selectedCount > 0 && (
        <span className="text-xs text-text-faint">
          {t('vocab.deckDetail.selectedCount', { count: selectedCount })}
        </span>
      )}
      <Button variant="secondary" disabled={!hasCards} onClick={onDeleteRequested}>
        {t('vocab.deckDetail.bulkDeleteButton')}
      </Button>
      <Button variant="secondary" disabled={!hasCards} onClick={onExport}>
        {t('vocab.deckDetail.bulkExportButton')}
      </Button>
    </div>
  )
}

/** 一括削除の確認（開発Todo_単語帳_v1.0 要件F追補）。確定前に必ず削除対象を一覧表示する
 * （チェック無しのときは絞り込み中の全件が対象になる旨も明示する）。 */
function VocabBulkDeleteConfirmPanel({
  targets,
  isAll,
  isDeleting,
  onConfirm,
  onCancel,
}: {
  targets: VocabCard[]
  isAll: boolean
  isDeleting: boolean
  onConfirm: () => void
  onCancel: () => void
}) {
  return (
    <Card className="flex flex-col gap-2 border-danger-text">
      <p className="text-sm font-medium text-text-primary">
        {t(
          isAll
            ? 'vocab.deckDetail.bulkDeleteConfirmTitleAll'
            : 'vocab.deckDetail.bulkDeleteConfirmTitle',
          { count: targets.length },
        )}
      </p>
      <p className="text-xs text-text-faint">{t('vocab.deckDetail.bulkDeleteConfirmIntro')}</p>
      <ul className="max-h-40 list-disc overflow-y-auto pl-5 text-xs text-text-secondary">
        {targets.map((card) => (
          <li key={card.id}>{card.term}</li>
        ))}
      </ul>
      <div className="flex justify-end gap-2">
        <Button type="button" variant="secondary" onClick={onCancel}>
          {t('common.action.cancel')}
        </Button>
        <Button type="button" disabled={isDeleting} onClick={onConfirm}>
          {t('vocab.deckDetail.bulkDeleteConfirmButton')}
        </Button>
      </div>
    </Card>
  )
}

/** 一括選択・一括削除の状態管理（開発Todo_単語帳_v1.0 要件F追補）。`VocabCardList`を100行
 * 以内に保つための分割（CODING_RULES.md「保守性（複雑度）」）。絞り込みが変わると表示対象の
 * 母集団が変わるため選択状態をリセットする（見えなくなったカードが選択されたまま一括削除/
 * エクスポートの対象に紛れ込むのを防ぐ）。これを副作用ではなく、レンダー中に前回の絞り込み
 * キーと比較して直接setStateする方式で行う（React公式が推奨する「propsが変わったときに
 * stateを調整する」パターン、useEffectによる連鎖的な再描画を避ける）。 */
function useVocabBulkSelection(
  deckId: number,
  cards: VocabCard[],
  filter: VocabCardFilterKey,
  cardTypeFilter: VocabCardTypeKey,
) {
  const queryClient = useQueryClient()
  const { showApiError } = useToast()
  const [selectedIds, setSelectedIds] = useState<Set<number>>(new Set())
  const [deleteTargets, setDeleteTargets] = useState<VocabCard[] | null>(null)

  const filterKey = `${filter}:${cardTypeFilter}`
  const [prevFilterKey, setPrevFilterKey] = useState(filterKey)
  if (filterKey !== prevFilterKey) {
    setPrevFilterKey(filterKey)
    setSelectedIds(new Set())
    setDeleteTargets(null)
  }

  const allSelected = cards.length > 0 && cards.every((card) => selectedIds.has(card.id))
  //: チェック（選択）が無い場合は絞り込み中の全件が対象（利用者の明示指示）。
  const bulkTargets = selectedIds.size > 0 ? cards.filter((card) => selectedIds.has(card.id)) : cards

  const bulkDeleteMutation = useMutation({
    mutationFn: (cardIds: number[]) => bulkDeleteVocabCards(deckId, cardIds),
    meta: { overlay: 'deleting' },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.vocabCards(deckId) })
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.vocabDeck(deckId) })
      setSelectedIds(new Set())
      setDeleteTargets(null)
    },
    onError: showApiError,
  })

  const toggleSelect = (cardId: number, checked: boolean) =>
    setSelectedIds((prev) => {
      const next = new Set(prev)
      if (checked) {
        next.add(cardId)
      } else {
        next.delete(cardId)
      }
      return next
    })

  const toggleSelectAll = (checked: boolean) =>
    setSelectedIds(checked ? new Set(cards.map((card) => card.id)) : new Set())

  return {
    selectedIds,
    allSelected,
    bulkTargets,
    deleteTargets,
    setDeleteTargets,
    bulkDeleteMutation,
    toggleSelect,
    toggleSelectAll,
  }
}

/** 単語帳詳細のカード一覧（絞り込み・並び替え・CRUD・チェック切り替え）。種類の絞り込み
 * （開発Todo_単語帳_v1.0 要件F F-U1「機能1」）を成績の絞り込みと独立に持つ。 */
export function VocabCardList({ deckId }: { deckId: number }) {
  const [filter, setFilter] = useState<VocabCardFilterKey>('ALL')
  const [cardTypeFilter, setCardTypeFilter] = useState<VocabCardTypeKey>('ALL')
  const [sort, setSort] = useState<(typeof SORTS)[number]>('REGISTERED')

  const cardsQuery = useQuery({
    queryKey: QUERY_KEYS.vocabCardsFiltered(deckId, filter, sort, cardTypeFilter),
    queryFn: () =>
      getVocabCards(deckId, filter, sort, cardTypeFilter === 'ALL' ? undefined : cardTypeFilter),
  })
  const cards = cardsQuery.data ?? []

  const {
    selectedIds,
    allSelected,
    bulkTargets,
    deleteTargets,
    setDeleteTargets,
    bulkDeleteMutation,
    toggleSelect,
    toggleSelectAll,
  } = useVocabBulkSelection(deckId, cards, filter, cardTypeFilter)

  const handleExport = () => {
    const blob = new Blob([buildVocabExportCsv(bulkTargets)], { type: 'text/csv;charset=utf-8' })
    downloadBlob(blob, t('vocab.deckDetail.bulkExportFilename'))
  }

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap gap-3">
        <CardTypeFilterSelect
          label={t('vocab.deckDetail.cardTypeFilterLabel')}
          value={cardTypeFilter}
          onChange={setCardTypeFilter}
        />
        <label className="flex flex-col gap-1 text-sm text-text-secondary">
          {t('vocab.deckDetail.filterLabel')}
          <select
            className="rounded-md border border-border-strong px-3 py-2 text-sm"
            value={filter}
            onChange={(e) => setFilter(e.target.value as VocabCardFilterKey)}
          >
            {VOCAB_CARD_FILTER_KEYS.map((key) => (
              <option key={key} value={key}>
                {t(`vocab.deckDetail.filterOptions.${key}`)}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sm text-text-secondary">
          {t('vocab.deckDetail.sortLabel')}
          <select
            className="rounded-md border border-border-strong px-3 py-2 text-sm"
            value={sort}
            onChange={(e) => setSort(e.target.value as (typeof SORTS)[number])}
          >
            {SORTS.map((key) => (
              <option key={key} value={key}>
                {t(`vocab.deckDetail.sortOptions.${key}`)}
              </option>
            ))}
          </select>
        </label>
      </div>

      <VocabBulkActionsBar
        allSelected={allSelected}
        selectedCount={selectedIds.size}
        hasCards={cards.length > 0}
        onToggleSelectAll={toggleSelectAll}
        onDeleteRequested={() => setDeleteTargets(bulkTargets)}
        onExport={handleExport}
      />
      {deleteTargets && (
        <VocabBulkDeleteConfirmPanel
          targets={deleteTargets}
          isAll={selectedIds.size === 0}
          isDeleting={bulkDeleteMutation.isPending}
          onConfirm={() => bulkDeleteMutation.mutate(deleteTargets.map((card) => card.id))}
          onCancel={() => setDeleteTargets(null)}
        />
      )}

      {cardsQuery.isLoading && <p className="text-sm text-text-faint">{t('common.loading')}</p>}
      {cardsQuery.isError && (
        <p className="text-sm text-danger-text">{apiErrorMessage(cardsQuery.error)}</p>
      )}
      {cardsQuery.data?.length === 0 && (
        <p className="text-sm text-text-faint">{t('vocab.deckDetail.cardsEmpty')}</p>
      )}

      {cards.map((card) => (
        <VocabCardRow
          key={card.id}
          deckId={deckId}
          card={card}
          isSelected={selectedIds.has(card.id)}
          onToggleSelect={(checked) => toggleSelect(card.id, checked)}
        />
      ))}
    </div>
  )
}
