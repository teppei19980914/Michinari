import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { CsvImportButtons } from './CsvImportButtons'

const onDownloadTemplate = vi.fn()
const onFileSelected = vi.fn()

function renderButtons(overrides: Partial<Parameters<typeof CsvImportButtons>[0]> = {}) {
  return render(
    <CsvImportButtons
      downloadLabel="テンプレートをダウンロード"
      selectLabel="CSVを取り込む"
      onDownloadTemplate={onDownloadTemplate}
      onFileSelected={onFileSelected}
      {...overrides}
    />,
  )
}

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('CsvImportButtons', () => {
  it('ダウンロードボタンでonDownloadTemplateが呼ばれる', async () => {
    renderButtons()
    await userEvent.click(screen.getByRole('button', { name: 'テンプレートをダウンロード' }))
    expect(onDownloadTemplate).toHaveBeenCalledTimes(1)
  })

  it('選択ボタンはファイル入力を開く（隠しinputをクリックする）', async () => {
    renderButtons()
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    const clickSpy = vi.spyOn(fileInput, 'click')
    await userEvent.click(screen.getByRole('button', { name: 'CSVを取り込む' }))
    expect(clickSpy).toHaveBeenCalledTimes(1)
  })

  it('ファイルを選ぶとonFileSelectedへそのファイルを渡す', async () => {
    renderButtons()
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    const file = new File(['a,b\n'], 'sample.csv', { type: 'text/csv' })
    await userEvent.upload(fileInput, file)
    expect(onFileSelected).toHaveBeenCalledWith(file)
    expect(fileInput.value).toBe('')
  })

  it('ファイル選択をキャンセルした場合はonFileSelectedを呼ばない', () => {
    renderButtons()
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    fireEvent.change(fileInput, { target: { files: [] } })
    expect(onFileSelected).not.toHaveBeenCalled()
  })

  it('selectDisabledがtrueのとき選択ボタンを無効化する', () => {
    renderButtons({ selectDisabled: true })
    const button = screen.getByRole('button', { name: 'CSVを取り込む' }) as HTMLButtonElement
    expect(button.disabled).toBe(true)
  })
})
