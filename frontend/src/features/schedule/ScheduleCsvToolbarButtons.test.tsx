import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { t } from '../../locales/t'
import { ScheduleCsvToolbarButtons } from './ScheduleCsvToolbarButtons'

const onDownloadTemplate = vi.fn()
const onImportFile = vi.fn()

function renderButtons() {
  return render(
    <ScheduleCsvToolbarButtons onDownloadTemplate={onDownloadTemplate} onImportFile={onImportFile} />,
  )
}

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('ScheduleCsvToolbarButtons', () => {
  it('テンプレートをダウンロードボタンでonDownloadTemplateが呼ばれる', async () => {
    renderButtons()
    await userEvent.click(screen.getByRole('button', { name: t('schedule.toolbar.downloadTemplate') }))
    expect(onDownloadTemplate).toHaveBeenCalledTimes(1)
  })

  it('CSVを取り込むボタンはファイル入力を開く（隠しinputをクリックする）', async () => {
    renderButtons()
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    const clickSpy = vi.spyOn(fileInput, 'click')
    await userEvent.click(screen.getByRole('button', { name: t('schedule.toolbar.importCsv') }))
    expect(clickSpy).toHaveBeenCalledTimes(1)
  })

  it('ファイルを選ぶとonImportFileへそのファイルを渡す', async () => {
    renderButtons()
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    const file = new File(['a,b\n'], 'schedule.csv', { type: 'text/csv' })
    await userEvent.upload(fileInput, file)
    expect(onImportFile).toHaveBeenCalledWith(file)
    expect(fileInput.value).toBe('')
  })

  it('ファイル選択をキャンセルした場合はonImportFileを呼ばない', () => {
    renderButtons()
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    fireEvent.change(fileInput, { target: { files: [] } })
    expect(onImportFile).not.toHaveBeenCalled()
  })
})
