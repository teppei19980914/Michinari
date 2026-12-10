import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { t } from '../../locales/t'
import { ScheduleCsvImportPanel } from './ScheduleCsvImportPanel'
import type { ScheduleDraft } from './scheduleDraftTypes'
import type { ScheduleCsvRowInput } from './scheduleCsvImport'

const onDismissErrors = vi.fn()
const onCancelPreview = vi.fn()
const onConfirm = vi.fn()
const onMoveRow = vi.fn()
const onInsertRowBelow = vi.fn()
const onRemoveRow = vi.fn()
const onFieldChange = vi.fn()
const onStatusChange = vi.fn()
const onCellChange = vi.fn()
const onRenameColumn = vi.fn()
const onMoveColumn = vi.fn()
const onRemoveColumn = vi.fn()
const columnHasAnyValue = vi.fn().mockReturnValue(false)

function emptyDraft(): ScheduleDraft {
  return { revision: 1, columns: [{ key: 'memo', id: 1, tempKey: null, name: '備考' }], items: [] }
}

function sampleRow(title: string): ScheduleCsvRowInput {
  return {
    title,
    description: null,
    plannedStartDate: '2026-12-01',
    plannedEndDate: '2026-12-10',
    status: 'NOT_STARTED',
    actualStartDate: null,
    actualEndDate: null,
  }
}

function renderPanel(overrides: Partial<Parameters<typeof ScheduleCsvImportPanel>[0]> = {}) {
  return render(
    <ScheduleCsvImportPanel
      fileError={null}
      rowErrors={[]}
      pendingRows={null}
      draft={emptyDraft()}
      frozenRowCount={0}
      frozenColumnCount={1}
      columnHasAnyValue={columnHasAnyValue}
      onMoveRow={onMoveRow}
      onInsertRowBelow={onInsertRowBelow}
      onRemoveRow={onRemoveRow}
      onFieldChange={onFieldChange}
      onStatusChange={onStatusChange}
      onCellChange={onCellChange}
      onRenameColumn={onRenameColumn}
      onMoveColumn={onMoveColumn}
      onRemoveColumn={onRemoveColumn}
      onDismissErrors={onDismissErrors}
      onCancelPreview={onCancelPreview}
      onConfirm={onConfirm}
      {...overrides}
    />,
  )
}

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('ScheduleCsvImportPanel', () => {
  it('エラー・プレビューのどちらも無いときは何も表示しない', () => {
    const { container } = renderPanel()
    expect(container.firstChild).toBe(null)
  })

  it('fileErrorがあればエラー文言を表示する', () => {
    renderPanel({ fileError: t('schedule.csvImport.errors.empty') })
    expect(screen.getByText(t('schedule.csvImport.errorsTitle'))).not.toBe(null)
    expect(screen.getByText(t('schedule.csvImport.errors.empty'))).not.toBe(null)
  })

  it('rowErrorsがあれば行番号付きの一覧を表示する', () => {
    renderPanel({ rowErrors: [{ rowNumber: 3, messages: ['A', 'B'] }] })
    expect(
      screen.getByText(
        t('schedule.csvImport.rowErrorLabel', { row: 3, message: `A${t('common.listSeparator')}B` }),
      ),
    ).not.toBe(null)
  })

  it('閉じるボタンでonDismissErrorsが呼ばれる', async () => {
    renderPanel({ fileError: t('schedule.csvImport.errors.empty') })
    await userEvent.click(screen.getByRole('button', { name: t('common.action.close') }))
    expect(onDismissErrors).toHaveBeenCalledTimes(1)
  })

  it('pendingRowsがあれば件数と実際のScheduleGridのプレビューを表示する（読み取り専用）', () => {
    renderPanel({ pendingRows: [sampleRow('作業A'), sampleRow('作業B')] })
    expect(screen.getByText(t('schedule.csvImport.previewTitle', { count: 2 }))).not.toBe(null)
    expect(screen.getAllByTestId('schedule-data-row')).toHaveLength(2)
    const titleInputs = screen.getAllByLabelText(t('schedule.columns.title')) as HTMLInputElement[]
    expect(titleInputs[0].disabled).toBe(true)
  })

  it('既存の行がある場合はプレビューで既存行＋新規行の両方を表示する', () => {
    const draft: ScheduleDraft = {
      revision: 1,
      columns: [],
      items: [
        {
          key: 'id:1',
          id: 1,
          tempKey: null,
          title: '既存の作業',
          description: null,
          plannedStartDate: '2026-11-01',
          plannedEndDate: '2026-11-10',
          status: 'NOT_STARTED',
          actualStartDate: null,
          actualEndDate: null,
          cells: {},
        },
      ],
    }
    renderPanel({ draft, pendingRows: [sampleRow('作業A')] })
    expect(screen.getAllByTestId('schedule-data-row')).toHaveLength(2)
    const titleInputs = screen.getAllByLabelText(t('schedule.columns.title')) as HTMLInputElement[]
    expect(titleInputs.map((input) => input.value)).toEqual(['既存の作業', '作業A'])
  })

  it('追加・キャンセルボタンでそれぞれonConfirm/onCancelPreviewが呼ばれる', async () => {
    renderPanel({ pendingRows: [sampleRow('作業A')] })
    await userEvent.click(screen.getByRole('button', { name: t('common.action.add') }))
    await userEvent.click(screen.getByRole('button', { name: t('common.action.cancel') }))
    expect(onConfirm).toHaveBeenCalledTimes(1)
    expect(onCancelPreview).toHaveBeenCalledTimes(1)
  })
})
