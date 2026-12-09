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
  type VocabImportPreview,
  type VocabImportRowRead,
} from '../../api/vocab'
import { QUERY_KEYS } from '../../constants/queryKeys'
import { buildVocabImportTemplateCsv, stripVocabImportHeaderRow } from './vocabImportTemplate'
import { VOCAB_CARD_TYPES_WITHOUT_ALL } from './vocabCardFilters'

/** プレビュー結果（件数・エラー・確定ボタン）の表示。親を100行以内に保つための分割
 * （CODING_RULES.md「保守性（複雑度）」）。 */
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
      <div>
        <Button disabled={preview.rows.length === 0 || isConfirming} onClick={onConfirm}>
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

/** テンプレートのダウンロード・ファイル選択ボタン＋隠しファイル入力欄。親を100行以内に
 * 保つための分割（CODING_RULES.md「保守性（複雑度）」）。 */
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
  const fileInputRef = useRef<HTMLInputElement>(null)

  const handleChange = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) {
      return
    }
    onFileSelected(file)
  }

  return (
    <>
      <div className="flex flex-wrap gap-2">
        <Button variant="secondary" onClick={onDownloadTemplate}>
          {t('vocab.deckDetail.bulkImportTemplateButton')}
        </Button>
        <Button
          variant="secondary"
          disabled={isPreviewing}
          onClick={() => fileInputRef.current?.click()}
        >
          {t('vocab.deckDetail.bulkImportFileSelectButton')}
        </Button>
        <input
          ref={fileInputRef}
          type="file"
          accept=".csv,text/csv"
          className="hidden"
          onChange={handleChange}
        />
      </div>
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
    mutationFn: (text: string) => previewVocabImport(deckId, text, importCardType),
    onSuccess: setPreview,
    onError: showApiError,
  })
  const confirmMutation = useMutation({
    mutationFn: (rows: VocabImportRowRead[]) =>
      confirmVocabImport(
        deckId,
        rows.map((row) => ({
          term: row.term,
          meaning: row.meaning,
          aliases: row.aliases,
          note: row.note,
          situation_text: row.situation_text,
          question_text: row.question_text,
        })),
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
    void file.text().then((rawText) => previewMutation.mutate(stripVocabImportHeaderRow(rawText)))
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
          onConfirm={() => confirmMutation.mutate(preview.rows)}
          isConfirming={confirmMutation.isPending}
        />
      )}
    </Card>
  )
}
