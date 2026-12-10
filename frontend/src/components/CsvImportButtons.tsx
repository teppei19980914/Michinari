import { useRef, type ChangeEvent } from 'react'
import { Button } from './Button'

/** テンプレートのダウンロード・ファイル選択ボタン＋隠しファイル入力欄。単語帳・スケジュール
 * の一括登録（CSV）で共通のため切り出す（CODING_RULES.md「①DRYの原則」）。 */
export function CsvImportButtons({
  downloadLabel,
  selectLabel,
  onDownloadTemplate,
  onFileSelected,
  selectDisabled = false,
}: {
  downloadLabel: string
  selectLabel: string
  onDownloadTemplate: () => void
  onFileSelected: (file: File) => void
  selectDisabled?: boolean
}) {
  const fileInputRef = useRef<HTMLInputElement>(null)

  function handleChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (file) {
      onFileSelected(file)
    }
  }

  return (
    <div className="flex flex-wrap gap-2">
      <Button variant="secondary" onClick={onDownloadTemplate}>
        {downloadLabel}
      </Button>
      <Button variant="secondary" disabled={selectDisabled} onClick={() => fileInputRef.current?.click()}>
        {selectLabel}
      </Button>
      <input
        ref={fileInputRef}
        type="file"
        accept=".csv,text/csv"
        className="hidden"
        onChange={handleChange}
      />
    </div>
  )
}
