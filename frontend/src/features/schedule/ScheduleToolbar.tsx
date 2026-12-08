import { t } from '../../locales/t'
import { Button } from '../../components/Button'
import { ScheduleCsvToolbarButtons } from './ScheduleCsvToolbarButtons'
import { ScheduleFrozenCountSelect } from './ScheduleFrozenCountSelect'

export type ScheduleToolbarProps = {
  readOnly: boolean
  frozenRowCount: number
  frozenColumnCount: number
  maxFrozenRowCount: number
  maxFrozenColumnCount: number
  canAddRow: boolean
  canAddColumn: boolean
  hasUnsavedChanges: boolean
  isSaving: boolean
  maxItems: number
  maxCustomColumns: number
  //: 「AIに修正案を依頼」ボタン（D-58、単位5）。生成中は無効化、終了した目標では非表示。
  isRequestingRevision: boolean
  //: ガントチャートパネルの表示・非表示（D-02改訂）。チェックボックス1つで切り替える。
  showGantt: boolean
  onChangeFrozenRowCount: (count: number) => void
  onChangeFrozenColumnCount: (count: number) => void
  onToggleShowGantt: (showGantt: boolean) => void
  onGoToToday: () => void
  onAddRow: () => void
  onAddColumn: () => void
  onDiscard: () => void
  onSave: () => void
  onRequestRevision: () => void
  //: CSV一括登録（開発Todo_スケジュール・ガントチャート_v1.1）のテンプレート配布・取り込み。
  onDownloadCsvTemplate: () => void
  onImportCsvFile: (file: File) => void
}

/** スケジュールタブのツールバー（3.1・D-24〜D-26）。 */
export function ScheduleToolbar({
  readOnly,
  frozenRowCount,
  frozenColumnCount,
  maxFrozenRowCount,
  maxFrozenColumnCount,
  canAddRow,
  canAddColumn,
  hasUnsavedChanges,
  isSaving,
  maxItems,
  maxCustomColumns,
  isRequestingRevision,
  showGantt,
  onChangeFrozenRowCount,
  onChangeFrozenColumnCount,
  onToggleShowGantt,
  onGoToToday,
  onAddRow,
  onAddColumn,
  onDiscard,
  onSave,
  onRequestRevision,
  onDownloadCsvTemplate,
  onImportCsvFile,
}: ScheduleToolbarProps) {
  function handleDiscard() {
    if (window.confirm(t('schedule.toolbar.discardConfirm'))) {
      onDiscard()
    }
  }

  return (
    <div className="flex flex-wrap items-center gap-3 rounded-md border border-border bg-surface-muted p-2">
      <ScheduleFrozenCountSelect
        label={t('schedule.toolbar.frozenRowsLabel')}
        value={frozenRowCount}
        max={maxFrozenRowCount}
        disabled={readOnly}
        onChange={onChangeFrozenRowCount}
      />

      <ScheduleFrozenCountSelect
        label={t('schedule.toolbar.frozenColumnsLabel')}
        value={frozenColumnCount}
        max={maxFrozenColumnCount}
        disabled={readOnly}
        onChange={onChangeFrozenColumnCount}
      />

      <label className="flex items-center gap-1 text-xs text-text-secondary">
        <input
          type="checkbox"
          checked={showGantt}
          onChange={(event) => onToggleShowGantt(event.target.checked)}
        />
        {t('schedule.toolbar.showGantt')}
      </label>

      {showGantt && (
        <Button variant="secondary" onClick={onGoToToday}>
          {t('schedule.toolbar.goToToday')}
        </Button>
      )}

      {!readOnly && (
        <>
          <Button variant="secondary" disabled={!canAddRow} onClick={onAddRow}>
            {t('schedule.toolbar.addRow')}
          </Button>
          <Button variant="secondary" disabled={!canAddColumn} onClick={onAddColumn}>
            {t('schedule.toolbar.addColumn')}
          </Button>
          <ScheduleCsvToolbarButtons
            onDownloadTemplate={onDownloadCsvTemplate}
            onImportFile={onImportCsvFile}
          />
          {!canAddRow && (
            <p className="text-xs text-text-faint">
              {t('schedule.toolbar.rowLimitReached', { max: maxItems })}
            </p>
          )}
          {!canAddColumn && (
            <p className="text-xs text-text-faint">
              {t('schedule.toolbar.columnLimitReached', { max: maxCustomColumns })}
            </p>
          )}
          <Button variant="secondary" disabled={!hasUnsavedChanges} onClick={handleDiscard}>
            {t('schedule.toolbar.discardChanges')}
          </Button>
          <Button variant="secondary" disabled={isRequestingRevision} onClick={onRequestRevision}>
            {t('schedule.toolbar.requestRevision')}
          </Button>
          <Button variant="primary" disabled={!hasUnsavedChanges || isSaving} onClick={onSave}>
            {t('schedule.toolbar.save')}
          </Button>
        </>
      )}
    </div>
  )
}
