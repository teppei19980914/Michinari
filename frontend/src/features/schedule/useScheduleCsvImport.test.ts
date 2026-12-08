import { afterEach, describe, expect, it, vi } from 'vitest'
import { act, renderHook } from '@testing-library/react'
import { t } from '../../locales/t'
import { useScheduleCsvImport } from './useScheduleCsvImport'
import type { useScheduleEditorState } from './useScheduleEditorState'
import type { ScheduleDraft } from './scheduleDraftTypes'

const downloadBlob = vi.hoisted(() => vi.fn())
vi.mock('../../utils/downloadBlob', () => ({ downloadBlob }))

const NOT_STARTED = t('schedule.status.NOT_STARTED')
const HEADER = 'title,description,plannedStartDate,plannedEndDate,status,actualStartDate,actualEndDate'

function emptyDraft(): ScheduleDraft {
  return { revision: 1, columns: [], items: [] }
}

function buildEditor(
  overrides: Partial<ReturnType<typeof useScheduleEditorState>> = {},
): ReturnType<typeof useScheduleEditorState> {
  return {
    today: '2026-12-08',
    draft: emptyDraft(),
    maxItems: 100,
    appendRows: vi.fn(),
    ...overrides,
  } as unknown as ReturnType<typeof useScheduleEditorState>
}

function csvFile(text: string): File {
  return new File([text], 'schedule.csv', { type: 'text/csv' })
}

afterEach(() => {
  vi.clearAllMocks()
})

describe('useScheduleCsvImport', () => {
  it('downloadTemplateはBlobとテンプレートのファイル名でdownloadBlobを呼ぶ', () => {
    const { result } = renderHook(() => useScheduleCsvImport(buildEditor()))
    act(() => result.current.downloadTemplate())
    expect(downloadBlob).toHaveBeenCalledTimes(1)
    expect(downloadBlob.mock.calls[0][0]).toBeInstanceOf(Blob)
    expect(downloadBlob.mock.calls[0][1]).toBe(t('schedule.csvImport.templateFilename'))
  })

  it('正しいCSVを選ぶとpendingRowsにプレビュー対象の行が入る', async () => {
    const { result } = renderHook(() => useScheduleCsvImport(buildEditor()))
    await act(() =>
      result.current.handleFileSelected(
        csvFile(`${HEADER}\n作業A,,2026-12-01,2026-12-10,${NOT_STARTED},,`),
      ),
    )
    expect(result.current.pendingRows).toHaveLength(1)
    expect(result.current.fileError).toBeNull()
    expect(result.current.rowErrors).toEqual([])
  })

  it('不正な行を含むCSVはfileError/rowErrorsが設定されpendingRowsは出ない', async () => {
    const { result } = renderHook(() => useScheduleCsvImport(buildEditor()))
    await act(() => result.current.handleFileSelected(csvFile(`${HEADER}\n,,,,,,`)))
    expect(result.current.pendingRows).toBeNull()
    expect(result.current.rowErrors.length).toBeGreaterThan(0)
  })

  it('confirmImportはpendingRowsをeditor.appendRowsへ渡しプレビューを閉じる', async () => {
    const appendRows = vi.fn()
    const { result } = renderHook(() => useScheduleCsvImport(buildEditor({ appendRows })))
    await act(() =>
      result.current.handleFileSelected(
        csvFile(`${HEADER}\n作業A,,2026-12-01,2026-12-10,${NOT_STARTED},,`),
      ),
    )
    act(() => result.current.confirmImport())
    expect(appendRows).toHaveBeenCalledTimes(1)
    expect(appendRows.mock.calls[0][0]).toHaveLength(1)
    expect(result.current.pendingRows).toBeNull()
  })

  it('confirmImportはpendingRowsが無いときappendRowsを呼ばない', () => {
    const appendRows = vi.fn()
    const { result } = renderHook(() => useScheduleCsvImport(buildEditor({ appendRows })))
    act(() => result.current.confirmImport())
    expect(appendRows).not.toHaveBeenCalled()
  })

  it('cancelPreviewはpendingRowsを破棄する', async () => {
    const { result } = renderHook(() => useScheduleCsvImport(buildEditor()))
    await act(() =>
      result.current.handleFileSelected(
        csvFile(`${HEADER}\n作業A,,2026-12-01,2026-12-10,${NOT_STARTED},,`),
      ),
    )
    act(() => result.current.cancelPreview())
    expect(result.current.pendingRows).toBeNull()
  })

  it('dismissErrorsはfileError/rowErrorsを両方消す', async () => {
    const { result } = renderHook(() => useScheduleCsvImport(buildEditor()))
    await act(() => result.current.handleFileSelected(csvFile(`${HEADER}\n,,,,,,`)))
    act(() => result.current.dismissErrors())
    expect(result.current.fileError).toBeNull()
    expect(result.current.rowErrors).toEqual([])
  })

  it('today/draft/maxItemsのいずれかが無いときは何もしない', async () => {
    const { result } = renderHook(() => useScheduleCsvImport(buildEditor({ today: null })))
    await act(() =>
      result.current.handleFileSelected(
        csvFile(`${HEADER}\n作業A,,2026-12-01,2026-12-10,${NOT_STARTED},,`),
      ),
    )
    expect(result.current.pendingRows).toBeNull()
    expect(result.current.fileError).toBeNull()
  })
})
