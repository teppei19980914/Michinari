import { t } from '../../locales/t'
import { CsvImportButtons } from '../../components/CsvImportButtons'

/** CSV一括登録（開発Todo_スケジュール・ガントチャート_v1.1）の、テンプレートダウンロード・
 * ファイル選択の2ボタン＋隠しファイル入力欄。ドロップダウンにはしない（設計確定事項）。
 * ボタン・隠し入力欄自体は単語帳の一括登録と共通のため`CsvImportButtons`へ委譲する
 * （CODING_RULES.md「①DRYの原則」）。 */
export function ScheduleCsvToolbarButtons({
  onDownloadTemplate,
  onImportFile,
}: {
  onDownloadTemplate: () => void
  onImportFile: (file: File) => void
}) {
  return (
    <CsvImportButtons
      downloadLabel={t('schedule.toolbar.downloadTemplate')}
      selectLabel={t('schedule.toolbar.importCsv')}
      onDownloadTemplate={onDownloadTemplate}
      onFileSelected={onImportFile}
    />
  )
}
