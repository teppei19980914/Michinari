/** 月次報告タブの表示・生成・保存の内容を固定する（Phase 22）。 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { t } from '../../locales/t'
import { ApiError } from '../../api/client'
import { renderWithProviders } from '../../test/renderWithProviders'
import { GOAL_ID, MONTHLY_PERIOD_KEY, makeWorkReport } from '../../test/fixtures'
import { WorkReportTab } from './WorkReportTab'

const getMonthlyReport = vi.hoisted(() => vi.fn())
const generateMonthlyReport = vi.hoisted(() => vi.fn())
const updateMonthlyReport = vi.hoisted(() => vi.fn())
vi.mock('../../api/closure', () => ({
  getMonthlyReport,
  generateMonthlyReport,
  updateMonthlyReport,
}))

// ブラウザAPI（URL.createObjectURL）に直接触るため差し替える。
const downloadBlob = vi.hoisted(() => vi.fn())
vi.mock('../../utils/downloadBlob', () => ({ downloadBlob }))

const getAiStatus = vi.hoisted(() => vi.fn())
vi.mock('../../api/ai', () => ({ getAiStatus }))

const saveButton = () => screen.getByRole('button', { name: t('common.action.save') })
const downloadButton = () =>
  screen.getByRole('button', { name: t('goals.workReport.downloadButton') })
const generateButton = () =>
  screen.getByRole('button', { name: t('goals.workReport.generateButton') })
const regenerateButton = () =>
  screen.getByRole('button', { name: t('goals.workReport.regenerateButton') })
const scoreSelect = () => screen.getByLabelText(t('goals.workReport.achievementScoreLabel'))

beforeEach(() => {
  vi.clearAllMocks()
  getMonthlyReport.mockResolvedValue(makeWorkReport())
  generateMonthlyReport.mockResolvedValue(makeWorkReport())
  updateMonthlyReport.mockResolvedValue(makeWorkReport())
  getAiStatus.mockResolvedValue({ authenticated: true, model_status: {}, login_in_progress: false })
})

afterEach(() => {
  cleanup()
})

describe('WorkReportTab の表示', () => {
  it('reads the monthly report', async () => {
    renderWithProviders(<WorkReportTab goalId={GOAL_ID} />)

    await waitFor(() => expect(getMonthlyReport).toHaveBeenCalledWith(GOAL_ID, undefined))
    expect(screen.getByLabelText(t('goals.workReport.periodLabelMonthly'))).toBeDefined()
  })

  it('shows the notes and next-month-goal fields', async () => {
    renderWithProviders(<WorkReportTab goalId={GOAL_ID} />)

    expect(await screen.findByLabelText(t('goals.workReport.reportNotesLabel'))).toBeDefined()
    expect(
      screen.getByLabelText(t('goals.workReport.nextGoalTextLabelMonthly')),
    ).toBeDefined()
  })

  it('tells the user nothing has been generated yet', async () => {
    getMonthlyReport.mockResolvedValue(null)
    renderWithProviders(<WorkReportTab goalId={GOAL_ID} />)

    expect(await screen.findByText(t('goals.workReport.empty'))).toBeDefined()
    // 未生成のうちは「生成」、生成済みなら「再生成」と出し分ける。
    expect(generateButton()).toBeDefined()
  })

  it('offers regenerating once a report exists', async () => {
    renderWithProviders(<WorkReportTab goalId={GOAL_ID} />)

    await waitFor(() => expect(regenerateButton()).toBeDefined())
  })

  it('shows a guidance notice instead of the generate button when AI is not configured', async () => {
    getAiStatus.mockResolvedValue({ authenticated: false, model_status: {}, login_in_progress: false })
    renderWithProviders(<WorkReportTab goalId={GOAL_ID} />)

    expect(await screen.findByText(t('aiUnconfigured.message'))).toBeDefined()
    expect(screen.queryByRole('button', { name: t('goals.workReport.regenerateButton') })).toBe(
      null,
    )
  })

  it('fills the form from the stored report', async () => {
    renderWithProviders(<WorkReportTab goalId={GOAL_ID} />)

    expect(
      (
        (await screen.findByLabelText(
          t('goals.workReport.businessSummaryLabel'),
        )) as HTMLTextAreaElement
      ).value,
    ).toBe('業務内容の要約')
    expect((scoreSelect() as HTMLSelectElement).value).toBe('3')
  })

  it('leaves the fields empty when the stored report has no text yet', async () => {
    getMonthlyReport.mockResolvedValue(
      makeWorkReport({
        business_summary: null,
        target_goal_text: null,
        achievement_score: null,
        achievement_reflection: null,
        next_goal_text: null,
        report_notes: null,
      }),
    )
    renderWithProviders(<WorkReportTab goalId={GOAL_ID} />)

    const summary = (await screen.findByLabelText(
      t('goals.workReport.businessSummaryLabel'),
    )) as HTMLTextAreaElement
    expect(summary.value).toBe('')
    expect((scoreSelect() as HTMLSelectElement).value).toBe('')
  })
})

describe('WorkReportTab の生成と保存', () => {
  it('generates for the period the user typed', async () => {
    const user = userEvent.setup()
    renderWithProviders(<WorkReportTab goalId={GOAL_ID} />)

    await waitFor(() => expect(regenerateButton()).toBeDefined())
    await user.type(screen.getByLabelText(t('goals.workReport.periodLabelMonthly')), '2026-08')
    await user.click(regenerateButton())

    await waitFor(() => expect(generateMonthlyReport).toHaveBeenCalledWith(GOAL_ID, '2026-08'))
  })

  it('explains a failed generation with a title and a retry hint instead of a silent empty screen', async () => {
    const user = userEvent.setup()
    getMonthlyReport.mockResolvedValue(null)
    generateMonthlyReport.mockRejectedValue(new ApiError('DATABASE_BUSY', 'busy'))
    renderWithProviders(<WorkReportTab goalId={GOAL_ID} />)

    await waitFor(() => expect(generateButton()).toBeDefined())
    await user.click(generateButton())

    expect(await screen.findByText(t('goals.workReport.generateFailedTitleMonthly'))).toBeTruthy()
    expect(screen.getByText(t('errors.DATABASE_BUSY'))).toBeTruthy()
  })

  it('explains a failed save with a title and a retry hint', async () => {
    const user = userEvent.setup()
    updateMonthlyReport.mockRejectedValue(new ApiError('DATABASE_BUSY', 'busy'))
    renderWithProviders(<WorkReportTab goalId={GOAL_ID} />)

    await waitFor(() => expect(saveButton()).toBeDefined())
    await user.click(saveButton())

    expect(await screen.findByText(t('goals.workReport.saveFailedTitleMonthly'))).toBeTruthy()
    expect(screen.getByText(t('errors.DATABASE_BUSY'))).toBeTruthy()
  })

  it('omits the period when the field is left empty so the server picks the current one', async () => {
    const user = userEvent.setup()
    renderWithProviders(<WorkReportTab goalId={GOAL_ID} />)

    await waitFor(() => expect(regenerateButton()).toBeDefined())
    await user.click(regenerateButton())

    // 空欄を空文字のまま送るとサーバ側で期間として解釈できないため、キーごと省く。
    await waitFor(() => expect(generateMonthlyReport).toHaveBeenCalledWith(GOAL_ID, undefined))
  })

  it('saves the edited monthly report including the notes', async () => {
    const user = userEvent.setup()
    renderWithProviders(<WorkReportTab goalId={GOAL_ID} />)

    const reflection = (await screen.findByLabelText(
      t('goals.workReport.achievementReflectionLabel'),
    )) as HTMLTextAreaElement
    await user.clear(reflection)
    await user.type(reflection, '書き直した振り返り')
    await user.selectOptions(scoreSelect(), '5')
    await user.click(saveButton())

    await waitFor(() => expect(updateMonthlyReport).toHaveBeenCalledOnce())
    expect(updateMonthlyReport).toHaveBeenCalledWith(GOAL_ID, MONTHLY_PERIOD_KEY, {
      target_goal_text: '当月の目標',
      business_summary: '業務内容の要約',
      achievement_score: 5,
      achievement_reflection: '書き直した振り返り',
      next_goal_text: '翌月の目標',
      report_notes: '特記事項',
    })
    expect(await screen.findByText(t('common.saveSucceeded'))).toBeDefined()
  })

  it('saves every field the reviewer rewrote', async () => {
    const user = userEvent.setup()
    renderWithProviders(<WorkReportTab goalId={GOAL_ID} />)

    // 生成された下書きは、そのまま提出せず人が書き直す前提の画面である（ロジック・プロンプト編17.9）。
    // どの欄の書き換えも送信へ届くことを確かめる。
    const rewrite = async (labelKey: string, text: string) => {
      const field = screen.getByLabelText(labelKey) as HTMLTextAreaElement
      await user.clear(field)
      await user.type(field, text)
    }

    await screen.findByLabelText(t('goals.workReport.businessSummaryLabel'))
    await rewrite(t('goals.workReport.targetGoalTextLabel'), '書き直した目標')
    await rewrite(t('goals.workReport.businessSummaryLabel'), '書き直した要約')
    await rewrite(t('goals.workReport.nextGoalTextLabelMonthly'), '書き直した翌月目標')
    await rewrite(t('goals.workReport.reportNotesLabel'), '書き直した特記事項')
    await user.click(saveButton())

    await waitFor(() => expect(updateMonthlyReport).toHaveBeenCalledOnce())
    expect(updateMonthlyReport.mock.calls[0][2]).toMatchObject({
      target_goal_text: '書き直した目標',
      business_summary: '書き直した要約',
      next_goal_text: '書き直した翌月目標',
      report_notes: '書き直した特記事項',
    })
  })

  it('sends null when the achievement score is cleared', async () => {
    const user = userEvent.setup()
    renderWithProviders(<WorkReportTab goalId={GOAL_ID} />)

    await screen.findByLabelText(t('goals.workReport.businessSummaryLabel'))
    await user.selectOptions(scoreSelect(), '')
    await user.click(saveButton())

    await waitFor(() => expect(updateMonthlyReport).toHaveBeenCalledOnce())
    expect(updateMonthlyReport.mock.calls[0][2]).toMatchObject({ achievement_score: null })
  })

  it('downloads the generated body as plain text named after the period', async () => {
    const user = userEvent.setup()
    renderWithProviders(<WorkReportTab goalId={GOAL_ID} />)

    await waitFor(() => expect(downloadButton()).toBeDefined())
    await user.click(downloadButton())

    expect(downloadBlob).toHaveBeenCalledOnce()
    expect(downloadBlob.mock.calls[0][1]).toBe(`monthly-${MONTHLY_PERIOD_KEY}.txt`)
  })
})

describe('WorkReportTab の対象月・報告月の表示', () => {
  it('shows the target month and the reporting month of the loaded report', async () => {
    renderWithProviders(<WorkReportTab goalId={GOAL_ID} />)

    expect(
      await screen.findByText(
        t('goals.workReport.periodHeaderMonthly', { target: '2026年9月', reporting: '2026年10月' }),
      ),
    ).toBeDefined()
  })

  it('takes the header from the loaded report, not from the typed period', async () => {
    const user = userEvent.setup()
    getMonthlyReport.mockImplementation((_goalId: number, period?: string) =>
      Promise.resolve(
        period === '2026-08'
          ? makeWorkReport({
              period_key: '2026-08',
              reporting_period_key: '2026-09',
              target_period_label: '2026年8月',
              reporting_period_label: '2026年9月',
            })
          : makeWorkReport(),
      ),
    )
    renderWithProviders(<WorkReportTab goalId={GOAL_ID} />)
    await screen.findByText(
      t('goals.workReport.periodHeaderMonthly', { target: '2026年9月', reporting: '2026年10月' }),
    )

    await user.type(screen.getByLabelText(t('goals.workReport.periodLabelMonthly')), '2026-08')

    expect(
      await screen.findByText(
        t('goals.workReport.periodHeaderMonthly', { target: '2026年8月', reporting: '2026年9月' }),
      ),
    ).toBeDefined()
  })
})
