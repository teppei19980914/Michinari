import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { t } from '../../locales/t'
import { apiErrorMessage } from '../../api/client'
import { renderWithProviders } from '../../test/renderWithProviders'
import { VocabBulkImportPanel } from './VocabBulkImportPanel'

const previewVocabImport = vi.hoisted(() => vi.fn())
const confirmVocabImport = vi.hoisted(() => vi.fn())
vi.mock('../../api/vocab', () => ({ previewVocabImport, confirmVocabImport }))

const downloadBlob = vi.hoisted(() => vi.fn())
vi.mock('../../utils/downloadBlob', () => ({ downloadBlob }))

const DECK_ID = 1

/** ファイル入力欄は視覚的に隠してあり、role でもラベルでも引けないため要素から直接取る
 * （`DataManagementPage.test.tsx`と同じ方針）。 */
const fileInput = (container: HTMLElement) =>
  container.querySelector('input[type="file"]') as HTMLInputElement

function csvFile(content: string, name = 'template.csv'): File {
  return new File([content], name, { type: 'text/csv' })
}

/** 一括エクスポート（`buildVocabExportCsv`）の見出し行（`isCombinedVocabExportFile`が
 * 一致を見る対象）と同じ組み立て方（CODING_RULES.md①DRYの原則、`vocabExport.test.ts`と
 * 同じ方針）。 */
function combinedHeaderLine(): string {
  return [
    t('vocab.deckDetail.cardTypeLabel'),
    t('vocab.deckDetail.termLabel'),
    t('vocab.deckDetail.meaningLabel'),
    t('vocab.deckDetail.aliasesLabel'),
    t('vocab.deckDetail.noteLabel'),
    t('vocab.deckDetail.situationTextLabel'),
    t('vocab.deckDetail.questionTextLabel'),
  ]
    .map((label) => `"${label}"`)
    .join(',')
}

beforeEach(() => {
  vi.clearAllMocks()
})

afterEach(() => {
  cleanup()
})

describe('VocabBulkImportPanel のテンプレート', () => {
  it('downloads a TERM template with the expected header row', async () => {
    const user = userEvent.setup()
    renderWithProviders(<VocabBulkImportPanel deckId={DECK_ID} />)

    await user.click(screen.getByRole('button', { name: t('vocab.deckDetail.bulkImportTemplateButton') }))

    await waitFor(() => expect(downloadBlob).toHaveBeenCalledOnce())
    expect(downloadBlob.mock.calls[0][1]).toBe(
      `${t('vocab.deckDetail.cardTypeOptions.TERM')}${t('vocab.deckDetail.bulkImportTemplateFilenameSuffix')}`,
    )
    const blob = downloadBlob.mock.calls[0][0] as Blob
    // `Blob.text()`はUTF-8デコード時にBOMを除去するため、本文はBOM無しの文字列と比較し、
    // BOMが実際に含まれることは生バイト列（UTF-8のBOM: EF BB BF）で別途確認する。
    expect(await blob.text()).toBe(
      `"${t('vocab.deckDetail.termLabel')}","${t('vocab.deckDetail.meaningLabel')}","${t(
        'vocab.deckDetail.aliasesLabel',
      )}","${t('vocab.deckDetail.noteLabel')}"\r\n`,
    )
    const firstBytes = new Uint8Array(await blob.arrayBuffer()).slice(0, 3)
    expect(Array.from(firstBytes)).toEqual([0xef, 0xbb, 0xbf])
  })

  it('downloads a SITUATION template after switching the type', async () => {
    const user = userEvent.setup()
    renderWithProviders(<VocabBulkImportPanel deckId={DECK_ID} />)

    await user.selectOptions(
      screen.getByLabelText(t('vocab.deckDetail.bulkImportCardTypeLabel')),
      t('vocab.deckDetail.cardTypeOptions.SITUATION'),
    )
    await user.click(screen.getByRole('button', { name: t('vocab.deckDetail.bulkImportTemplateButton') }))

    expect(downloadBlob.mock.calls[0][1]).toBe(
      `${t('vocab.deckDetail.cardTypeOptions.SITUATION')}${t('vocab.deckDetail.bulkImportTemplateFilenameSuffix')}`,
    )
  })
})

describe('VocabBulkImportPanel のファイル取り込み', () => {
  it('strips the header row and previews the remaining rows', async () => {
    previewVocabImport.mockResolvedValue({
      rows: [{ line_number: 1, term: '用語', meaning: '意味', aliases: null, note: null, card_type: 'TERM' }],
      errors: [],
      duplicate_count: 0,
      duplicates: [],
    })
    const { container } = renderWithProviders(<VocabBulkImportPanel deckId={DECK_ID} />)

    fireEvent.change(fileInput(container), {
      target: { files: [csvFile('﻿"用語","意味"\r\n用語,意味\r\n')] },
    })

    await waitFor(() =>
      expect(previewVocabImport).toHaveBeenCalledWith(DECK_ID, '用語,意味\r\n', 'TERM'),
    )
    expect(await screen.findByText(/取り込む件数: 1件/)).toBeDefined()
    expect(screen.getByText('template.csv', { exact: false })).toBeDefined()
  })

  it('shows error rows from the preview', async () => {
    previewVocabImport.mockResolvedValue({
      rows: [],
      errors: [{ line_number: 1, reason: 'term is empty' }],
      duplicate_count: 0,
      duplicates: [],
    })
    const { container } = renderWithProviders(<VocabBulkImportPanel deckId={DECK_ID} />)

    fireEvent.change(fileInput(container), { target: { files: [csvFile('見出し\r\n,意味\r\n')] } })

    expect(await screen.findByText(/1行目: term is empty/)).toBeDefined()
  })

  it('disables the confirm button when there are no importable rows', async () => {
    previewVocabImport.mockResolvedValue({
      rows: [],
      errors: [{ line_number: 1, reason: 'term is empty' }],
      duplicate_count: 0,
      duplicates: [],
    })
    const { container } = renderWithProviders(<VocabBulkImportPanel deckId={DECK_ID} />)

    fireEvent.change(fileInput(container), { target: { files: [csvFile('見出し\r\n,意味\r\n')] } })

    const button = (await screen.findByRole('button', {
      name: t('vocab.deckDetail.bulkImportConfirmButton'),
    })) as HTMLButtonElement
    expect(button.disabled).toBe(true)
  })

  it('does nothing when the file dialog is dismissed without a file', async () => {
    const { container } = renderWithProviders(<VocabBulkImportPanel deckId={DECK_ID} />)

    fireEvent.change(fileInput(container), { target: { files: [] } })

    await new Promise((resolve) => setTimeout(resolve, 0))
    expect(previewVocabImport).not.toHaveBeenCalled()
  })

  it('opens the file dialog from the file-select button', async () => {
    const user = userEvent.setup()
    const { container } = renderWithProviders(<VocabBulkImportPanel deckId={DECK_ID} />)
    const click = vi.spyOn(fileInput(container), 'click')

    await user.click(screen.getByRole('button', { name: t('vocab.deckDetail.bulkImportFileSelectButton') }))

    expect(click).toHaveBeenCalledOnce()
  })

  it('clears the preview and selected file name when switching the card type', async () => {
    const user = userEvent.setup()
    previewVocabImport.mockResolvedValue({
      rows: [{ line_number: 1, term: '用語', meaning: '意味', aliases: null, note: null, card_type: 'TERM' }],
      errors: [],
      duplicate_count: 0,
      duplicates: [],
    })
    const { container } = renderWithProviders(<VocabBulkImportPanel deckId={DECK_ID} />)
    fireEvent.change(fileInput(container), { target: { files: [csvFile('見出し\r\n用語,意味\r\n')] } })
    await screen.findByText(/取り込む件数: 1件/)

    await user.selectOptions(
      screen.getByLabelText(t('vocab.deckDetail.bulkImportCardTypeLabel')),
      t('vocab.deckDetail.cardTypeOptions.SITUATION'),
    )

    expect(screen.queryByText(/取り込む件数/)).toBeNull()
    expect(screen.queryByText('template.csv', { exact: false })).toBeNull()
  })

  it('shows a toast when the preview request fails', async () => {
    const error = new Error('取得失敗')
    previewVocabImport.mockRejectedValue(error)
    const { container } = renderWithProviders(<VocabBulkImportPanel deckId={DECK_ID} />)

    fireEvent.change(fileInput(container), { target: { files: [csvFile('見出し\r\n用語,意味\r\n')] } })

    expect(await screen.findByText(apiErrorMessage(error))).toBeDefined()
  })

  it('shows a toast when the confirm request fails', async () => {
    const user = userEvent.setup()
    previewVocabImport.mockResolvedValue({
      rows: [{ line_number: 1, term: '用語', meaning: '意味', aliases: null, note: null, card_type: 'TERM' }],
      errors: [],
      duplicate_count: 0,
      duplicates: [],
    })
    const error = new Error('確定失敗')
    confirmVocabImport.mockRejectedValue(error)
    const { container } = renderWithProviders(<VocabBulkImportPanel deckId={DECK_ID} />)
    fireEvent.change(fileInput(container), { target: { files: [csvFile('見出し\r\n用語,意味\r\n')] } })
    await screen.findByText(/取り込む件数: 1件/)

    await user.click(screen.getByRole('button', { name: t('vocab.deckDetail.bulkImportConfirmButton') }))

    expect(await screen.findByText(apiErrorMessage(error))).toBeDefined()
  })

  it('confirms with the mapped rows and clears state on success', async () => {
    const user = userEvent.setup()
    previewVocabImport.mockResolvedValue({
      rows: [{ line_number: 1, term: '用語', meaning: '意味', aliases: '別名', note: '補足', card_type: 'TERM' }],
      errors: [],
      duplicate_count: 0,
      duplicates: [],
    })
    confirmVocabImport.mockResolvedValue({ created_count: 1, updated_count: 0 })
    const { container } = renderWithProviders(<VocabBulkImportPanel deckId={DECK_ID} />)
    fireEvent.change(fileInput(container), { target: { files: [csvFile('見出し\r\n用語,意味\r\n')] } })
    await screen.findByText(/取り込む件数: 1件/)

    await user.click(screen.getByRole('button', { name: t('vocab.deckDetail.bulkImportConfirmButton') }))

    await waitFor(() =>
      expect(confirmVocabImport).toHaveBeenCalledWith(
        DECK_ID,
        [
          {
            term: '用語',
            meaning: '意味',
            aliases: '別名',
            note: '補足',
            situation_text: undefined,
            question_text: undefined,
            card_type: 'TERM',
          },
        ],
        'TERM',
      ),
    )
    await waitFor(() => expect(screen.queryByText(/取り込む件数/)).toBeNull())
  })
})

describe('VocabBulkImportPanel の統一フォーマット取込み（一括エクスポートの再取込み、R-224）', () => {
  it('detects the combined export header and previews with card_type null', async () => {
    previewVocabImport.mockResolvedValue({
      rows: [
        { line_number: 1, term: '用語1', meaning: '意味1', aliases: null, note: null, card_type: 'TERM' },
      ],
      errors: [],
      duplicate_count: 0,
      duplicates: [],
    })
    const { container } = renderWithProviders(<VocabBulkImportPanel deckId={DECK_ID} />)

    fireEvent.change(fileInput(container), {
      target: {
        files: [
          csvFile(
            `\uFEFF${combinedHeaderLine()}\r\n"用語","用語1","意味1","","","",""\r\n`,
            '単語帳エクスポート.csv',
          ),
        ],
      },
    })

    await waitFor(() =>
      expect(previewVocabImport).toHaveBeenCalledWith(
        DECK_ID,
        '"用語","用語1","意味1","","","",""\r\n',
        null,
      ),
    )
    expect(await screen.findByText(/取り込む件数: 1件/)).toBeDefined()
  })

  it('does not treat a single-type template file as combined', async () => {
    previewVocabImport.mockResolvedValue({
      rows: [{ line_number: 1, term: '用語1', meaning: '意味1', aliases: null, note: null, card_type: 'TERM' }],
      errors: [],
      duplicate_count: 0,
      duplicates: [],
    })
    const { container } = renderWithProviders(<VocabBulkImportPanel deckId={DECK_ID} />)

    fireEvent.change(fileInput(container), {
      target: { files: [csvFile('見出し\r\n用語1,意味1\r\n')] },
    })

    await waitFor(() =>
      expect(previewVocabImport).toHaveBeenCalledWith(DECK_ID, '用語1,意味1\r\n', 'TERM'),
    )
  })

  it('confirms combined-format rows carrying each row\'s own card_type', async () => {
    const user = userEvent.setup()
    previewVocabImport.mockResolvedValue({
      rows: [
        { line_number: 1, term: '用語1', meaning: '意味1', aliases: null, note: null, card_type: 'TERM' },
        {
          line_number: 2,
          term: '見出し1',
          meaning: '最善の対応1',
          aliases: null,
          note: null,
          situation_text: '状況1',
          question_text: null,
          card_type: 'SITUATION',
        },
      ],
      errors: [],
      duplicate_count: 0,
      duplicates: [],
    })
    confirmVocabImport.mockResolvedValue({ created_count: 2, updated_count: 0 })
    const { container } = renderWithProviders(<VocabBulkImportPanel deckId={DECK_ID} />)
    fireEvent.change(fileInput(container), {
      target: {
        files: [csvFile(`\uFEFF${combinedHeaderLine()}\r\n"用語","用語1","意味1","","","",""\r\n`)],
      },
    })
    await screen.findByText(/取り込む件数: 2件/)

    await user.click(screen.getByRole('button', { name: t('vocab.deckDetail.bulkImportConfirmButton') }))

    await waitFor(() =>
      expect(confirmVocabImport).toHaveBeenCalledWith(
        DECK_ID,
        [
          {
            term: '用語1',
            meaning: '意味1',
            aliases: null,
            note: null,
            situation_text: undefined,
            question_text: undefined,
            card_type: 'TERM',
          },
          {
            term: '見出し1',
            meaning: '最善の対応1',
            aliases: null,
            note: null,
            situation_text: '状況1',
            question_text: null,
            card_type: 'SITUATION',
          },
        ],
        'TERM',
      ),
    )
  })
})

describe('VocabBulkImportPanel の重複（上書き確認）', () => {
  it('shows a diff of the changed fields for a duplicate row', async () => {
    previewVocabImport.mockResolvedValue({
      rows: [],
      errors: [],
      duplicate_count: 1,
      duplicates: [
        {
          line_number: 1,
          existing_card_id: 99,
          term: 'あいう',
          meaning: '新しい意味',
          aliases: null,
          note: null,
          card_type: 'TERM',
          existing_term: 'アイウ',
          existing_meaning: '旧い意味',
          existing_aliases: null,
          existing_note: null,
        },
      ],
    })
    const { container } = renderWithProviders(<VocabBulkImportPanel deckId={DECK_ID} />)

    fireEvent.change(fileInput(container), { target: { files: [csvFile('見出し\r\nあいう,新しい意味\r\n')] } })

    expect(await screen.findByText(/重複（上書き対象 1件）/)).toBeDefined()
    expect(screen.getByText(`${t('vocab.deckDetail.termLabel')}: アイウ → あいう`)).toBeDefined()
    expect(screen.getByText(`${t('vocab.deckDetail.meaningLabel')}: 旧い意味 → 新しい意味`)).toBeDefined()
  })

  it('shows a diff of the changed fields for a duplicate SITUATION row', async () => {
    const user = userEvent.setup()
    previewVocabImport.mockResolvedValue({
      rows: [],
      errors: [],
      duplicate_count: 1,
      duplicates: [
        {
          line_number: 1,
          existing_card_id: 99,
          term: '新しい見出し',
          meaning: '最善の対応',
          aliases: null,
          note: null,
          card_type: 'SITUATION',
          situation_text: '新しい状況',
          question_text: null,
          existing_term: '旧い見出し',
          existing_meaning: '最善の対応',
          existing_aliases: null,
          existing_note: null,
          existing_situation_text: '旧い状況',
          existing_question_text: null,
        },
      ],
    })
    const { container } = renderWithProviders(<VocabBulkImportPanel deckId={DECK_ID} />)

    await user.selectOptions(
      screen.getByLabelText(t('vocab.deckDetail.bulkImportCardTypeLabel')),
      t('vocab.deckDetail.cardTypeOptions.SITUATION'),
    )
    fireEvent.change(fileInput(container), {
      target: { files: [csvFile('見出し\r\n新しい見出し,新しい状況,,最善の対応,\r\n')] },
    })

    expect(await screen.findByText(/重複（上書き対象 1件）/)).toBeDefined()
    expect(screen.getByText(`${t('vocab.deckDetail.headingLabel')}: 旧い見出し → 新しい見出し`)).toBeDefined()
    expect(
      screen.getByText(`${t('vocab.deckDetail.situationTextLabel')}: 旧い状況 → 新しい状況`),
    ).toBeDefined()
    expect(screen.queryByText(new RegExp(`^${t('vocab.deckDetail.bestActionLabel')}:`))).toBeNull()
  })

  it('shows "no changes" when the duplicate content is identical', async () => {
    previewVocabImport.mockResolvedValue({
      rows: [],
      errors: [],
      duplicate_count: 1,
      duplicates: [
        {
          line_number: 1,
          existing_card_id: 99,
          term: 'アイウ',
          meaning: '意味',
          aliases: null,
          note: null,
          card_type: 'TERM',
          existing_term: 'アイウ',
          existing_meaning: '意味',
          existing_aliases: null,
          existing_note: null,
        },
      ],
    })
    const { container } = renderWithProviders(<VocabBulkImportPanel deckId={DECK_ID} />)

    fireEvent.change(fileInput(container), { target: { files: [csvFile('見出し\r\nアイウ,意味\r\n')] } })

    expect(await screen.findByText(t('vocab.deckDetail.bulkImportDuplicateNoChange'))).toBeDefined()
  })

  it('enables the confirm button when there are only duplicates and no new rows', async () => {
    previewVocabImport.mockResolvedValue({
      rows: [],
      errors: [],
      duplicate_count: 1,
      duplicates: [
        {
          line_number: 1,
          existing_card_id: 99,
          term: 'アイウ',
          meaning: '新しい意味',
          aliases: null,
          note: null,
          card_type: 'TERM',
          existing_term: 'アイウ',
          existing_meaning: '旧い意味',
          existing_aliases: null,
          existing_note: null,
        },
      ],
    })
    const { container } = renderWithProviders(<VocabBulkImportPanel deckId={DECK_ID} />)
    fireEvent.change(fileInput(container), { target: { files: [csvFile('見出し\r\nアイウ,新しい意味\r\n')] } })
    await screen.findByText(/重複（上書き対象 1件）/)

    const button = (await screen.findByRole('button', {
      name: t('vocab.deckDetail.bulkImportConfirmButton'),
    })) as HTMLButtonElement

    expect(button.disabled).toBe(false)
  })

  it('confirms duplicates as overwrite rows carrying existing_card_id', async () => {
    const user = userEvent.setup()
    previewVocabImport.mockResolvedValue({
      rows: [{ line_number: 2, term: '新用語', meaning: '新意味', aliases: null, note: null, card_type: 'TERM' }],
      errors: [],
      duplicate_count: 1,
      duplicates: [
        {
          line_number: 1,
          existing_card_id: 99,
          term: 'アイウ',
          meaning: '新しい意味',
          aliases: null,
          note: null,
          card_type: 'TERM',
          existing_term: 'アイウ',
          existing_meaning: '旧い意味',
          existing_aliases: null,
          existing_note: null,
        },
      ],
    })
    confirmVocabImport.mockResolvedValue({ created_count: 1, updated_count: 1 })
    const { container } = renderWithProviders(<VocabBulkImportPanel deckId={DECK_ID} />)
    fireEvent.change(fileInput(container), {
      target: { files: [csvFile('見出し\r\nアイウ,新しい意味\r\n新用語,新意味\r\n')] },
    })
    await screen.findByText(/重複（上書き対象 1件）/)

    await user.click(screen.getByRole('button', { name: t('vocab.deckDetail.bulkImportConfirmButton') }))

    await waitFor(() =>
      expect(confirmVocabImport).toHaveBeenCalledWith(
        DECK_ID,
        [
          {
            term: '新用語',
            meaning: '新意味',
            aliases: null,
            note: null,
            situation_text: undefined,
            question_text: undefined,
            card_type: 'TERM',
          },
          {
            term: 'アイウ',
            meaning: '新しい意味',
            aliases: null,
            note: null,
            situation_text: undefined,
            question_text: undefined,
            existing_card_id: 99,
            card_type: 'TERM',
          },
        ],
        'TERM',
      ),
    )
  })
})
