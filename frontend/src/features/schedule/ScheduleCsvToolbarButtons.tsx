import { useRef, type ChangeEvent } from 'react'
import { t } from '../../locales/t'
import { Button } from '../../components/Button'

/** CSV一括登録（開発Todo_スケジュール・ガントチャート_v1.1）の、テンプレートダウンロード・
 * ファイル選択の2ボタン＋隠しファイル入力欄。ドロップダウンにはしない（設計確定事項）。
 * `ScheduleToolbar`を1関数100行以内に収めるための分離（CODING_RULES.md「保守性（複雑度）」）。 */
export function ScheduleCsvToolbarButtons({
  onDownloadTemplate,
  onImportFile,
}: {
  onDownloadTemplate: () => void
  onImportFile: (file: File) => void
}) {
  const fileInputRef = useRef<HTMLInputElement>(null)

  function handleChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (file) {
      onImportFile(file)
    }
  }

  return (
    <>
      <Button variant="secondary" onClick={onDownloadTemplate}>
        {t('schedule.toolbar.downloadTemplate')}
      </Button>
      <Button variant="secondary" onClick={() => fileInputRef.current?.click()}>
        {t('schedule.toolbar.importCsv')}
      </Button>
      <input
        ref={fileInputRef}
        type="file"
        accept=".csv,text/csv"
        className="hidden"
        onChange={handleChange}
      />
    </>
  )
}
