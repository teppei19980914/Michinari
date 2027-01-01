import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { t } from '../../locales/t'
import { Card } from '../../components/Card'
import { Button } from '../../components/Button'
import { CsvImportButtons } from '../../components/CsvImportButtons'
import { useToast } from '../../components/toastContext'
import { downloadBlob } from '../../utils/downloadBlob'
import {
  confirmVocabImport,
  previewVocabImport,
  type VocabCardType,
  type VocabImportDuplicate,
  type VocabImportPreview,
} from '../../api/vocab'
import { QUERY_KEYS } from '../../constants/queryKeys'
import { buildVocabImportTemplateCsv, stripVocabImportHeaderRow } from './vocabImportTemplate'
import { isCombinedVocabExportFile } from './vocabExport'
import { VOCAB_CARD_TYPES_WITHOUT_ALL } from './vocabCardFilters'

type DuplicateFieldDiff = {
  label: string
  existingValue: string
  newValue: string
}

/** 重複行1件分の、項目ごとの新旧差分（開発Todo_単語帳_v1.0 要件F追補、重複時の上書き確認用
 * の差分表示）。列見出しは既存のカード入力欄のラベルをそのまま使う（CODING_RULES.md
 * ①DRYの原則、新規文言を増やさない。`vocabImportTemplate.ts`の列見出しと同じ方針）。各行
 * 自身の`card_type`で判定する（統一フォーマット取込み〈R-224〉では種類が行ごとに混在する
 * ため、呼び出し側が一括で1つの種類を決め打ちできない）。 */
function duplicateFieldDiffs(duplicate: VocabImportDuplicate): DuplicateFieldDiff[] {
  const toText = (value: string | null | undefined) => value ?? ''
  const fields: DuplicateFieldDiff[] =
    duplicate.card_type === 'TERM'
      ? [
          { label: t('vocab.deckDetail.termLabel'), existingValue: duplicate.existing_term, newValue: duplicate.term },
          {
            label: t('vocab.deckDetail.meaningLabel'),
            existingValue: duplicate.existing_meaning,
            newValue: duplicate.meaning,
          },
          {
            label: t('vocab.deckDetail.aliasesLabel'),
            existingValue: toText(duplicate.existing_aliases),
            newValue: toText(duplicate.aliases),
          },
          {
            label: t('vocab.deckDetail.noteLabel'),
            existingValue: toText(duplicate.existing_note),
            newValue: toText(duplicate.note),
          },
        ]
      : [
          {
            label: t('vocab.deckDetail.headingLabel'),
            existingValue: duplicate.existing_term,
            newValue: duplicate.term,
          },
          {
            label: t('vocab.deckDetail.situationTextLabel'),
            existingValue: toText(duplicate.existing_situation_text),
            newValue: toText(duplicate.situation_text),
          },
          {
            label: t('vocab.deckDetail.questionTextLabel'),
            existingValue: toText(duplicate.existing_question_text),
            newValue: toText(duplicate.question_text),
          },
          {
            label: t('vocab.deckDetail.bestActionLabel'),
            existingValue: duplicate.existing_meaning,
            newValue: duplicate.meaning,
          },
          {
            label: t('vocab.deckDetail.explanationLabel'),
            existingValue: toText(duplicate.existing_note),
            newValue: toText(duplicate.note),
          },
        ]
  return fields.filter((field) => field.existingValue !== field.newValue)
}

/** 重複（既存カードと一致した行）の一覧。確定すると各行の既存カードが新データで上書き
 * される旨と、項目ごとの差分を表示する（開発Todo_単語帳_v1.0 要件F追補）。 */
function VocabImportDuplicateList({ duplicates }: { duplicates: VocabImportDuplicate[] }) {
  if (duplicates.length === 0) return null
  return (
    <div className="flex flex-col gap-2 rounded-md border border-border p-3">
      <p className="text-sm font-medium text-text-primary">
        {t('vocab.deckDetail.bulkImportDuplicateSectionTitle', { count: duplicates.length })}
      </p>
      <p className="text-xs text-text-faint">{t('vocab.deckDetail.bulkImportDuplicateIntro')}</p>
      <ul className="flex flex-col gap-2">
        {duplicates.map((duplicate) => {
          const diffs = duplicateFieldDiffs(duplicate)
          return (
            <li key={duplicate.line_number} className="rounded-md bg-surface-muted p-2 text-xs">
              <p className="font-medium text-text-secondary">
                {t('vocab.deckDetail.bulkImportDuplicateRowHeading', { line: duplicate.line_number })}
              </p>
              {diffs.length === 0 ? (
                <p className="mt-1 text-text-faint">{t('vocab.deckDetail.bulkImportDuplicateNoChange')}</p>
              ) : (
                diffs.map((field) => (
                  <p key={field.label} className="mt-1 text-text-secondary">
                    {t('vocab.deckDetail.bulkImportDuplicateFieldChange', field)}
                  </p>
                ))
              )}
            </li>
          )
        })}
      </ul>
    </div>
  )
}

/** プレビュー結果（件数・エラー・重複差分・確定ボタン）の表示。親を100行以内に保つための
 * 分割（CODING_RULES.md「保守性（複雑度）」）。 */
function VocabImportPreviewResult({
  preview,
  onConfirm,
  isConfirming,
}: {
  preview: VocabImportPreview
  onConfirm: () => void
  isConfirming: boolean
}) {
  return (
    <div className="flex flex-col gap-2 rounded-md border border-border p-3">
      <p className="text-sm text-text-secondary">
        {t('vocab.deckDetail.bulkImportSummary', {
          rowCount: preview.rows.length,
          errorCount: preview.errors.length,
          duplicateCount: preview.duplicate_count,
        })}
      </p>
      {preview.errors.length > 0 && (
        <ul className="flex flex-col gap-1 text-xs text-danger-text">
          {preview.errors.map((error) => (
            <li key={error.line_number}>
              {t('vocab.deckDetail.bulkImportErrorRow', {
                line: error.line_number,
                reason: error.reason,
              })}
            </li>
          ))}
        </ul>
      )}
      <VocabImportDuplicateList duplicates={preview.duplicates} />
      <div>
        <Button
          disabled={(preview.rows.length === 0 && preview.duplicates.length === 0) || isConfirming}
          onClick={onConfirm}
        >
          {t('vocab.deckDetail.bulkImportConfirmButton')}
        </Button>
      </div>
    </div>
  )
}

/** 一括登録の、取り込む種類（用語／シチュエーション）の選択。 */
function CardTypeSelect({
  value,
  onChange,
}: {
  value: VocabCardType
  onChange: (value: VocabCardType) => void
}) {
  return (
    <label className="flex flex-col gap-1 text-sm text-text-secondary">
      {t('vocab.deckDetail.bulkImportCardTypeLabel')}
      <select
        className="rounded-md border border-border-strong px-3 py-2 text-sm"
        value={value}
        onChange={(e) => onChange(e.target.value as VocabCardType)}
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

/** テンプレートのダウンロード・ファイル選択ボタン＋隠しファイル入力欄。ボタン・隠し入力欄
 * 自体はスケジュールの一括登録と共通のため`CsvImportButtons`へ委譲する
 * （CODING_RULES.md「①DRYの原則」）。親を100行以内に保つための分割でもある
 * （CODING_RULES.md「保守性（複雑度）」）。 */
function VocabBulkImportFilePicker({
  onDownloadTemplate,
  onFileSelected,
  isPreviewing,
  fileName,
}: {
  onDownloadTemplate: () => void
  onFileSelected: (file: File) => void
  isPreviewing: boolean
  fileName: string | null
}) {
  return (
    <>
      <CsvImportButtons
        downloadLabel={t('vocab.deckDetail.bulkImportTemplateButton')}
        selectLabel={t('vocab.deckDetail.bulkImportFileSelectButton')}
        onDownloadTemplate={onDownloadTemplate}
        onFileSelected={onFileSelected}
        selectDisabled={isPreviewing}
      />
      {fileName && (
        <p className="text-xs text-text-faint">
          {t('vocab.deckDetail.bulkImportSelectedFile', { fileName })}
        </p>
      )}
    </>
  )
}

/** 一括登録（テンプレートのダウンロード→Excel等で記入→ファイルを選んで取り込む）。
 * 開発Todo_単語登録画面UI刷新_v1.0 D-02〜D-05。自由形式のテキスト貼り付け欄・書き出し機能は
 * 廃止した。サーバー側の解析・プレビュー・確定APIは無改修で流用する（1行目の見出し行だけ
 * フロントエンドで読み飛ばす）。 */
export function VocabBulkImportPanel({ deckId }: { deckId: number }) {
  const queryClient = useQueryClient()
  const { showApiError } = useToast()
  const [importCardType, setImportCardType] = useState<VocabCardType>('TERM')
  const [preview, setPreview] = useState<VocabImportPreview | null>(null)
  const [fileName, setFileName] = useState<string | null>(null)

  const previewMutation = useMutation({
    mutationFn: ({ text, isCombined }: { text: string; isCombined: boolean }) =>
      previewVocabImport(deckId, text, isCombined ? null : importCardType),
    onSuccess: setPreview,
    onError: showApiError,
  })
  const confirmMutation = useMutation({
    mutationFn: (previewToConfirm: VocabImportPreview) =>
      confirmVocabImport(
        deckId,
        [
          ...previewToConfirm.rows.map((row) => ({
            term: row.term,
            meaning: row.meaning,
            aliases: row.aliases,
            note: row.note,
            situation_text: row.situation_text,
            question_text: row.question_text,
            card_type: row.card_type,
          })),
          //: 既存カードと一致した行（重複）は、新規作成ではなくそのカードを上書きする対象
          //: として送る（開発Todo_単語帳_v1.0 要件F追補、重複時の上書き確認）。
          ...previewToConfirm.duplicates.map((duplicate) => ({
            term: duplicate.term,
            meaning: duplicate.meaning,
            aliases: duplicate.aliases,
            note: duplicate.note,
            situation_text: duplicate.situation_text,
            question_text: duplicate.question_text,
            existing_card_id: duplicate.existing_card_id,
            card_type: duplicate.card_type,
          })),
        ],
        importCardType,
      ),
    meta: { overlay: 'saving' },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.vocabCards(deckId) })
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.vocabDeck(deckId) })
      setPreview(null)
      setFileName(null)
    },
    onError: showApiError,
  })

  const handleDownloadTemplate = () => {
    const blob = new Blob([buildVocabImportTemplateCsv(importCardType)], {
      type: 'text/csv;charset=utf-8',
    })
    downloadBlob(
      blob,
      `${t(`vocab.deckDetail.cardTypeOptions.${importCardType}`)}${t('vocab.deckDetail.bulkImportTemplateFilenameSuffix')}`,
    )
  }

  const handleFileSelected = (file: File) => {
    setFileName(file.name)
    setPreview(null)
    void file.text().then((rawText) =>
      previewMutation.mutate({
        text: stripVocabImportHeaderRow(rawText),
        //: 一括エクスポート済みの統一フォーマット（種類列付き7列）をそのままアップロードした
        //: 場合は、選択中の種類（TERM/SITUATION）によらず種類混在のまま取り込む
        //: （開発Todo_単語帳_一括操作拡張_v1.0追補 R-224）。
        isCombined: isCombinedVocabExportFile(rawText),
      }),
    )
  }

  return (
    <Card className="flex flex-col gap-2">
      <h2 className="text-sm font-semibold text-text-primary">
        {t('vocab.deckDetail.bulkImportTitle')}
      </h2>
      <p className="text-sm text-text-secondary">{t('vocab.deckDetail.bulkImportIntro')}</p>
      <CardTypeSelect
        value={importCardType}
        onChange={(value) => {
          setImportCardType(value)
          setPreview(null)
          setFileName(null)
        }}
      />
      <VocabBulkImportFilePicker
        onDownloadTemplate={handleDownloadTemplate}
        onFileSelected={handleFileSelected}
        isPreviewing={previewMutation.isPending}
        fileName={fileName}
      />

      {preview && (
        <VocabImportPreviewResult
          preview={preview}
          onConfirm={() => confirmMutation.mutate(preview)}
          isConfirming={confirmMutation.isPending}
        />
      )}
    </Card>
  )
}
