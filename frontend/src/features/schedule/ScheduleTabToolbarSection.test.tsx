import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { t } from '../../locales/t'
import { ScheduleTabToolbarSection } from './ScheduleTabToolbarSection'
import type { ScheduleDraft } from './scheduleDraftTypes'
import type { useScheduleCsvImport } from './useScheduleCsvImport'
import type { useScheduleEditorState } from './useScheduleEditorState'

const noop = vi.fn()
const columnHasAnyValue = vi.fn().mockReturnValue(false)

function emptyDraft(): ScheduleDraft {
  return { revision: 1, columns: [], items: [] }
}

function buildEditor(): ReturnType<typeof useScheduleEditorState> {
  return {
    moveRow: noop,
    insertRowBelow: noop,
    removeRow: noop,
    updateItem: noop,
    changeStatus: noop,
    updateCell: noop,
    renameColumn: noop,
    moveColumn: noop,
    removeColumn: noop,
  } as unknown as ReturnType<typeof useScheduleEditorState>
}

function buildCsvImport(
  overrides: Partial<ReturnType<typeof useScheduleCsvImport>> = {},
): ReturnType<typeof useScheduleCsvImport> {
  return {
    fileError: null,
    rowErrors: [],
    pendingRows: null,
    downloadTemplate: noop,
    handleFileSelected: noop,
    dismissErrors: noop,
    cancelPreview: noop,
    confirmImport: noop,
    ...overrides,
  } as unknown as ReturnType<typeof useScheduleCsvImport>
}

function renderSection(overrides: { readOnly?: boolean; csvImport?: ReturnType<typeof useScheduleCsvImport> } = {}) {
  return render(
    <ScheduleTabToolbarSection
      readOnly={overrides.readOnly ?? false}
      frozenRowCount={0}
      frozenColumnCount={1}
      maxFrozenRowCount={5}
      maxFrozenColumnCount={7}
      canAddRow={true}
      canAddColumn={true}
      hasUnsavedChanges={false}
      isSaving={false}
      maxItems={100}
      maxCustomColumns={10}
      isRequestingRevision={false}
      showGantt={true}
      onChangeFrozenRowCount={noop}
      onChangeFrozenColumnCount={noop}
      onToggleShowGantt={noop}
      onGoToToday={noop}
      onAddRow={noop}
      onAddColumn={noop}
      onDiscard={noop}
      onSave={noop}
      onRequestRevision={noop}
      csvImport={overrides.csvImport ?? buildCsvImport()}
      editor={buildEditor()}
      draft={emptyDraft()}
      columnHasAnyValue={columnHasAnyValue}
    />,
  )
}

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('ScheduleTabToolbarSection', () => {
  it('ツールバーのCSVボタンへcsvImportのdownloadTemplate/handleFileSelectedを渡す', async () => {
    const downloadTemplate = vi.fn()
    renderSection({ csvImport: buildCsvImport({ downloadTemplate }) })
    await userEvent.click(screen.getByRole('button', { name: t('schedule.toolbar.downloadTemplate') }))
    expect(downloadTemplate).toHaveBeenCalledTimes(1)
  })

  it('エラー・プレビューが無いときはCSV一括登録パネルを表示しない', () => {
    renderSection()
    expect(screen.queryByText(t('schedule.csvImport.errorsTitle'))).toBe(null)
  })

  it('fileErrorがあればCSV一括登録パネルにエラーを表示する', () => {
    renderSection({ csvImport: buildCsvImport({ fileError: t('schedule.csvImport.errors.empty') }) })
    expect(screen.getByText(t('schedule.csvImport.errorsTitle'))).not.toBe(null)
  })

  it('閲覧のみのときはエラーがあってもCSV一括登録パネルを表示しない', () => {
    renderSection({
      readOnly: true,
      csvImport: buildCsvImport({ fileError: t('schedule.csvImport.errors.empty') }),
    })
    expect(screen.queryByText(t('schedule.csvImport.errorsTitle'))).toBe(null)
  })
})
