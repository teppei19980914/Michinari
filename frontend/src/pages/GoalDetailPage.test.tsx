/** 目標詳細の、種別ごとのタブ構成と状態遷移の操作を固定する（Phase 35）。
 *
 * タブ構成を取り違えると、読書目標に試験科目タブが出るなど種別に存在しない設定を促してしまう。
 * 状態遷移（開始・中断・再開・クローズ）はこの画面にしか入口がなく、出し分けを誤ると
 * 目標を進められなくなる。再開時のリソース超過だけは一般的なエラー表示ではなく専用の説明を
 * 出す必要があり（原因が配分にあると分からないと利用者が対処できない）、ここを特に固定する。
 *
 * 各タブの中身はタブごとのテストが担うため、ここでは正しいタブが並ぶことと切り替わることを見る。 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { t } from '../locales/t'
import { ROUTES } from '../constants/routes'
import { ApiError } from '../api/client'
import { ERROR_CODES } from '../constants/errorCodes'
import { renderWithProviders } from '../test/renderWithProviders'
import { GOAL_ID, makeGoalDetail, makeSubject } from '../test/fixtures'
import { GoalDetailPage } from './GoalDetailPage'

const getGoal = vi.hoisted(() => vi.fn())
const activateGoal = vi.hoisted(() => vi.fn())
const pauseGoal = vi.hoisted(() => vi.fn())
const resumeGoal = vi.hoisted(() => vi.fn())
const navigate = vi.hoisted(() => vi.fn())
const completeGoal = vi.hoisted(() => vi.fn())
const abandonGoal = vi.hoisted(() => vi.fn())
// 子タブが同じモジュールから取り込むため、描画されうる関数はすべて用意しておく。
vi.mock('../api/goals', () => ({
  getGoal,
  activateGoal,
  pauseGoal,
  resumeGoal,
  completeGoal,
  abandonGoal,
  updateGoal: vi.fn(),
  createSubject: vi.fn(),
  updateSubject: vi.fn(),
  deleteSubject: vi.fn(),
  fixSubjectDate: vi.fn(),
  createMaterial: vi.fn(),
  updateMaterial: vi.fn(),
  deleteMaterial: vi.fn(),
  deactivateMaterial: vi.fn(),
  createBook: vi.fn(),
  updateBook: vi.fn(),
  createWorkAssignment: vi.fn(),
  updateWorkAssignment: vi.fn(),
  createLoadProfile: vi.fn(),
  updateLoadProfile: vi.fn(),
  deleteLoadProfile: vi.fn(),
  listSlotAllocations: vi.fn(() => Promise.resolve([])),
  updateSlotAllocations: vi.fn(),
}))

vi.mock('../api/records', () => ({ getToday: vi.fn(() => Promise.resolve(null)) }))

// 一時停止・完了・中断の確認モーダルが公開停止の警告判定に使うため用意する
// （27行目のコメントと同じ理由）。
const hasPublishedTargetsForGoal = vi.hoisted(() => vi.fn())
vi.mock('../api/publish', () => ({ hasPublishedTargetsForGoal }))

// スケジュールタブ（単位3）が子として取り込むため用意する（27行目のコメントと同じ理由）。
const getSchedule = vi.hoisted(() =>
  vi.fn(() =>
    Promise.resolve({
      revision: 0,
      frozen_row_count: 0,
      frozen_column_count: 1,
      today: '2026-11-23',
      max_items: 100,
      max_custom_columns: 10,
      gantt_day_width_min_rem: 1.75,
      gantt_day_width_max_rem: 4.5,
      columns: [],
      items: [],
    }),
  ),
)
vi.mock('../api/schedule', () => ({
  getSchedule,
  saveSchedule: vi.fn(),
  updateScheduleViewSetting: vi.fn(),
}))
vi.mock('../api/resources', () => ({
  getHolidayCoverage: vi.fn(() => Promise.resolve({ holidays: [], year_from: 1955, year_to: 2027 })),
}))

// 目標相談チャット（S09）タブが子として取り込むため、AI接続状態と上限取得も用意しておく
// （27行目のコメントと同じ理由）。
const getAiStatus = vi.hoisted(() =>
  vi.fn(() => Promise.resolve({ authenticated: true, model_status: {}, login_in_progress: false })),
)
vi.mock('../api/ai', () => ({ getAiStatus }))
vi.mock('../api/goalConsultation', () => ({
  getGoalConsultationLimits: vi.fn(() => Promise.resolve({ max_question_chars: 500 })),
  askGoalConsultationQuestion: vi.fn(),
  getGoalConsultationHistory: vi.fn(() => Promise.resolve([])),
  deleteGoalConsultationHistoryItem: vi.fn(),
  getGoalConsultationConversations: vi.fn(() =>
    Promise.resolve([{ id: 1, title: '', created_at: '2026-01-01T00:00:00' }]),
  ),
  createGoalConsultationConversation: vi.fn(),
  deleteGoalConsultationConversation: vi.fn(),
}))

// URL から目標IDを読むため、ルートパラメータを固定する。
vi.mock('react-router-dom', async (importOriginal) => ({
  ...(await importOriginal<typeof import('react-router-dom')>()),
  useParams: () => ({ goalId: String(GOAL_ID) }),
  useNavigate: () => navigate,
}))

const tabButton = (labelKey: string) => screen.queryByRole('button', { name: t(labelKey) })

beforeEach(() => {
  vi.clearAllMocks()
  getGoal.mockResolvedValue(makeGoalDetail({ available_operations: ['PAUSE', 'COMPLETE', 'ABANDON'] }))
  activateGoal.mockResolvedValue(undefined)
  pauseGoal.mockResolvedValue(undefined)
  resumeGoal.mockResolvedValue({ warnings: [] })
  hasPublishedTargetsForGoal.mockResolvedValue({ has_published_targets: false })
})

afterEach(() => {
  cleanup()
})

describe('GoalDetailPage の読み込みとエラー', () => {
  it('shows the loading text until the goal arrives', () => {
    getGoal.mockReturnValue(new Promise(() => undefined))
    renderWithProviders(<GoalDetailPage />)

    expect(screen.getByText(t('common.loading'))).toBeDefined()
  })

  it('shows the localized message when the goal cannot be read', async () => {
    getGoal.mockRejectedValue(new ApiError('VALIDATION_ERROR', 'サーバ側の文言'))
    renderWithProviders(<GoalDetailPage />)

    expect(await screen.findByText(t('errors.VALIDATION_ERROR'))).toBeDefined()
  })
})

describe('GoalDetailPage の種別ごとのタブ構成', () => {
  it('shows the exam tabs for an exam goal', async () => {
    renderWithProviders(<GoalDetailPage />)

    await screen.findByText('目標A')
    expect(tabButton('goals.detail.tabs.subjects')).not.toBeNull()
    expect(tabButton('goals.detail.tabs.materials')).not.toBeNull()
    expect(tabButton('goals.detail.tabs.loadProfile')).not.toBeNull()
    expect(tabButton('goals.detail.tabs.schedule')).not.toBeNull()
    expect(tabButton('goals.detail.tabs.goalConsultation')).not.toBeNull()
    expect(tabButton('goals.detail.tabs.book')).toBeNull()
    expect(tabButton('goals.detail.tabs.workAssignment')).toBeNull()
    // 資格試験目標は2026-12にスロット配分を撤廃したため配分タブを持たない。
    expect(tabButton('goals.detail.tabs.resourceAllocation')).toBeNull()
  })

  it('shows the reading tabs for a reading goal', async () => {
    getGoal.mockResolvedValue(makeGoalDetail({ category: 'READING' }))
    renderWithProviders(<GoalDetailPage />)

    await screen.findByText('目標A')
    expect(tabButton('goals.detail.tabs.book')).not.toBeNull()
    expect(tabButton('goals.detail.tabs.resourceAllocation')).not.toBeNull()
    // 読書は定量的な進捗管理を行わないため、試験科目・教材・負荷プロファイルは出さない。
    // 目標相談チャットはS10で読書・仕事へ展開したため出す（開発Todo v1.1 V1）。
    expect(tabButton('goals.detail.tabs.subjects')).toBeNull()
    expect(tabButton('goals.detail.tabs.materials')).toBeNull()
    expect(tabButton('goals.detail.tabs.loadProfile')).toBeNull()
    expect(tabButton('goals.detail.tabs.schedule')).not.toBeNull()
    expect(tabButton('goals.detail.tabs.goalConsultation')).not.toBeNull()
  })

  it('shows the work tabs for a work goal', async () => {
    getGoal.mockResolvedValue(makeGoalDetail({ category: 'WORK' }))
    renderWithProviders(<GoalDetailPage />)

    await screen.findByText('目標A')
    expect(tabButton('goals.detail.tabs.workAssignment')).not.toBeNull()
    expect(tabButton('goals.detail.tabs.monthlyReport')).not.toBeNull()
    expect(tabButton('goals.detail.tabs.semiannualReview')).not.toBeNull()
    // 仕事はスロットを奪い合わないため配分タブを持たない。
    // 目標相談チャットはS10で読書・仕事へ展開したため出す（開発Todo v1.1 V1）。
    expect(tabButton('goals.detail.tabs.resourceAllocation')).toBeNull()
    expect(tabButton('goals.detail.tabs.schedule')).not.toBeNull()
    expect(tabButton('goals.detail.tabs.goalConsultation')).not.toBeNull()
  })

  it('switches the shown tab when another one is picked', async () => {
    const user = userEvent.setup()
    renderWithProviders(<GoalDetailPage />)

    await screen.findByText('目標A')
    await user.click(tabButton('goals.detail.tabs.subjects')!)

    expect(
      await screen.findByRole('button', { name: t('goals.subjects.addTitle') }),
    ).toBeDefined()
  })

  it('renders the resource allocation tab content for a reading goal', async () => {
    // 読書目標のリソース配分タブは、タブボタンは出るのに中身が描画されない
    // 実装漏れが過去に発生した（GoalDetailPage.tsxの種別ごとの描画分岐からREADINGが
    // 抜けていた）。ボタンの存在だけでなく中身が出ることまで確認して再発を防ぐ。
    const user = userEvent.setup()
    getGoal.mockResolvedValue(makeGoalDetail({ category: 'READING' }))
    renderWithProviders(<GoalDetailPage />)

    await screen.findByText('目標A')
    await user.click(tabButton('goals.detail.tabs.resourceAllocation')!)

    expect(
      await screen.findByText(t('goals.resourceAllocation.optionalForReading')),
    ).toBeDefined()
  })

  it('renders the goal consultation tab content for an exam goal', async () => {
    // タブボタンは出るのに中身が描画されない実装漏れ（直上のテストと同種の事故）を防ぐため、
    // ボタンの存在だけでなく中身（タブ見出し）が出ることまで確認する（開発Todo U7）。
    const user = userEvent.setup()
    renderWithProviders(<GoalDetailPage />)

    await screen.findByText('目標A')
    await user.click(tabButton('goals.detail.tabs.goalConsultation')!)

    expect(await screen.findByText(t('goalConsultation.disclaimer'))).toBeDefined()
  })

  it('renders the goal consultation tab content for a reading goal', async () => {
    // S10で読書へ展開した際、タブ構成（READING_TABS）には追加したのに描画側
    // （activeTab分岐）がEXAM専用ブロックの中に残っていて中身が空白になる、という同種の
    // 実装漏れを防ぐ（開発Todo v1.1 F-02）。
    const user = userEvent.setup()
    getGoal.mockResolvedValue(makeGoalDetail({ category: 'READING' }))
    renderWithProviders(<GoalDetailPage />)

    await screen.findByText('目標A')
    await user.click(tabButton('goals.detail.tabs.goalConsultation')!)

    expect(await screen.findByText(t('goalConsultation.disclaimer'))).toBeDefined()
  })

  it('renders the goal consultation tab content for a work goal', async () => {
    const user = userEvent.setup()
    getGoal.mockResolvedValue(makeGoalDetail({ category: 'WORK' }))
    renderWithProviders(<GoalDetailPage />)

    await screen.findByText('目標A')
    await user.click(tabButton('goals.detail.tabs.goalConsultation')!)

    expect(await screen.findByText(t('goalConsultation.disclaimer'))).toBeDefined()
  })

  it('renders the schedule tab content for an exam goal (not just the tab button)', async () => {
    // goalConsultationと同種の実装漏れ（ボタンは出るが中身が空白）を防ぐ確認
    // （開発Todo_スケジュール・ガントチャート_v1.1 単位3、D-01）。
    const user = userEvent.setup()
    renderWithProviders(<GoalDetailPage />)

    await screen.findByText('目標A')
    await user.click(tabButton('goals.detail.tabs.schedule')!)

    expect(await screen.findByText(t('schedule.intro'))).toBeDefined()
    expect(getSchedule).toHaveBeenCalledWith(GOAL_ID)
  })

  it('opens directly on the schedule tab when linked with ?tab=schedule (13.8, unit 5)', async () => {
    // 日次報告・ダッシュボードの「修正案があります」案内リンク（ROUTES.goalScheduleTab）
    // が実際にスケジュールタブへ直接遷移できることを確認する。
    renderWithProviders(<GoalDetailPage />, { initialEntries: ['/goals/1?tab=schedule'] })

    await screen.findByText('目標A')
    expect(await screen.findByText(t('schedule.intro'))).toBeDefined()
  })

  it('falls back to the basic info tab for an unknown ?tab value', async () => {
    renderWithProviders(<GoalDetailPage />, { initialEntries: ['/goals/1?tab=unknown'] })

    await screen.findByText('目標A')
    expect(tabButton('goals.detail.tabs.basicInfo')).not.toBeNull()
    expect(screen.queryByText(t('schedule.intro'))).toBe(null)
  })

  it('renders the schedule tab content for a reading goal and a work goal', async () => {
    const user = userEvent.setup()
    for (const category of ['READING', 'WORK'] as const) {
      getGoal.mockResolvedValue(makeGoalDetail({ category }))
      const { unmount } = renderWithProviders(<GoalDetailPage />)
      await screen.findByText('目標A')
      await user.click(tabButton('goals.detail.tabs.schedule')!)
      expect(await screen.findByText(t('schedule.intro'))).toBeDefined()
      unmount()
    }
  })

  it('widens the page (removes max-w-3xl) only while the schedule tab is shown', async () => {
    // D-31: スケジュールタブ表示中だけ目標詳細画面の幅の制限を外す。他のタブでは
    // max-w-3xlを維持する（他画面と同じ見た目を変えない）。
    const user = userEvent.setup()
    renderWithProviders(<GoalDetailPage />)

    await screen.findByText('目標A')
    const container = screen.getByText('目標A').closest('.mx-auto')
    expect(container?.className).toContain('max-w-3xl')

    await user.click(tabButton('goals.detail.tabs.schedule')!)
    await screen.findByText(t('schedule.intro'))
    expect(container?.className).toContain('max-w-full')
    expect(container?.className).not.toContain('max-w-3xl')

    await user.click(tabButton('goals.detail.tabs.basicInfo')!)
    expect(container?.className).toContain('max-w-3xl')
  })
})

describe('GoalDetailPage の状態遷移', () => {
  it('offers starting a draft goal', async () => {
    const user = userEvent.setup()
    getGoal.mockResolvedValue(
      makeGoalDetail({ status: 'DRAFT', available_operations: ['ACTIVATE', 'ARCHIVE', 'DELETE'] }),
    )
    renderWithProviders(<GoalDetailPage />)

    await user.click(await screen.findByRole('button', { name: t('goals.detail.action.activate') }))

    await waitFor(() => expect(activateGoal).toHaveBeenCalledWith(GOAL_ID))
  })

  it('offers pausing, completing and abandoning an active goal, pausing after confirmation', async () => {
    const user = userEvent.setup()
    renderWithProviders(<GoalDetailPage />)

    await user.click(await screen.findByRole('button', { name: t('goals.detail.action.pause') }))
    expect(pauseGoal).not.toHaveBeenCalled()
    await user.click(await screen.findByRole('button', { name: t('goals.pause.confirmButton') }))

    await waitFor(() => expect(pauseGoal).toHaveBeenCalledWith(GOAL_ID))
    expect(
      screen.getByRole('button', { name: t('goals.detail.action.complete.EXAM') }),
    ).toBeDefined()
    expect(
      screen.getByRole('button', { name: t('goals.detail.action.abandon.EXAM') }),
    ).toBeDefined()
  })

  it('shows the publish cascade warning before pausing a goal with published targets', async () => {
    const user = userEvent.setup()
    hasPublishedTargetsForGoal.mockResolvedValue({ has_published_targets: true })
    renderWithProviders(<GoalDetailPage />)

    await user.click(await screen.findByRole('button', { name: t('goals.detail.action.pause') }))

    expect(await screen.findByText(t('goals.publishCascadeWarning'))).toBeTruthy()
  })

  it('offers only the operations the server allows, so a paused goal cannot be completed', async () => {
    getGoal.mockResolvedValue(
      makeGoalDetail({ status: 'PAUSED', available_operations: ['RESUME', 'ABANDON'] }),
    )
    renderWithProviders(<GoalDetailPage />)

    expect(await screen.findByRole('button', { name: t('goals.detail.action.resume') })).toBeDefined()
    expect(
      screen.queryByRole('button', { name: t('goals.detail.action.complete.EXAM') }),
    ).toBeNull()
  })

  it('disables completing an exam goal until every subject has its result', async () => {
    getGoal.mockResolvedValue(
      makeGoalDetail({
        status: 'ACTIVE',
        available_operations: ['PAUSE', 'COMPLETE', 'ABANDON'],
        exam_subjects: [makeSubject({ exam_result: null })],
      }),
    )
    renderWithProviders(<GoalDetailPage />)

    const completeButton = await screen.findByRole('button', {
      name: t('goals.detail.action.complete.EXAM'),
    })
    expect((completeButton as HTMLButtonElement).disabled).toBe(true)
    expect(screen.getByText(t('goals.detail.completeDisabledHint'))).toBeDefined()
  })

  it('completes a reading goal and moves to the export screen', async () => {
    const user = userEvent.setup()
    getGoal.mockResolvedValue(
      makeGoalDetail({
        category: 'READING',
        status: 'ACTIVE',
        available_operations: ['PAUSE', 'COMPLETE', 'ABANDON'],
      }),
    )
    completeGoal.mockResolvedValue({})
    renderWithProviders(<GoalDetailPage />)

    await user.click(
      await screen.findByRole('button', { name: t('goals.detail.action.complete.READING') }),
    )
    await user.click(screen.getByRole('button', { name: t('goals.end.complete.confirmButton') }))

    await waitFor(() => expect(completeGoal).toHaveBeenCalledWith(GOAL_ID))
    expect(navigate).toHaveBeenCalledWith(ROUTES.goalExport(GOAL_ID))
  })

  it('shows the warnings the server returns when a goal is resumed', async () => {
    const user = userEvent.setup()
    getGoal.mockResolvedValue(
      makeGoalDetail({ status: 'PAUSED', available_operations: ['RESUME'] }),
    )
    resumeGoal.mockResolvedValue({ warnings: ['QUOTA_INCREASED'] })
    renderWithProviders(<GoalDetailPage />)

    await user.click(await screen.findByRole('button', { name: t('goals.detail.action.resume') }))

    expect(await screen.findByText(t('goals.resumeWarnings.QUOTA_INCREASED'))).toBeDefined()
  })

  it('offers resuming a paused goal', async () => {
    const user = userEvent.setup()
    getGoal.mockResolvedValue(makeGoalDetail({ status: 'PAUSED', available_operations: ['RESUME'] }))
    renderWithProviders(<GoalDetailPage />)

    await user.click(await screen.findByRole('button', { name: t('goals.detail.action.resume') }))

    await waitFor(() => expect(resumeGoal).toHaveBeenCalledWith(GOAL_ID))
  })

  it('explains that the allocation is the reason when resuming is refused', async () => {
    const user = userEvent.setup()
    getGoal.mockResolvedValue(makeGoalDetail({ status: 'PAUSED', available_operations: ['RESUME'] }))
    resumeGoal.mockRejectedValue(new ApiError(ERROR_CODES.RESOURCE_EXCEEDED, 'サーバ側の文言'))
    renderWithProviders(<GoalDetailPage />)

    await user.click(await screen.findByRole('button', { name: t('goals.detail.action.resume') }))

    // 一般的なエラー表示ではなく、配分を見直すよう促す専用の説明を出す。
    expect(await screen.findByText(t('goals.detail.resumeError'))).toBeDefined()
  })

  it('falls back to the generic error for any other refusal', async () => {
    const user = userEvent.setup()
    getGoal.mockResolvedValue(makeGoalDetail({ status: 'PAUSED', available_operations: ['RESUME'] }))
    resumeGoal.mockRejectedValue(new ApiError('VALIDATION_ERROR', 'サーバ側の文言'))
    renderWithProviders(<GoalDetailPage />)

    await user.click(await screen.findByRole('button', { name: t('goals.detail.action.resume') }))

    expect(await screen.findByText(t('errors.VALIDATION_ERROR'))).toBeDefined()
    expect(screen.queryByText(t('goals.detail.resumeError'))).toBeNull()
  })

  it('says a closed goal is read only, and offers resuming it when the server allows it', async () => {
    getGoal.mockResolvedValue(
      makeGoalDetail({ status: 'CLOSED_WITHOUT_RESULT', available_operations: ['RESUME'] }),
    )
    renderWithProviders(<GoalDetailPage />)

    expect(await screen.findByText(t('goals.detail.readOnlyNotice'))).toBeDefined()
    expect(screen.getByRole('button', { name: t('goals.detail.action.resume') })).toBeDefined()
    expect(screen.queryByRole('button', { name: t('goals.detail.action.pause') })).toBeNull()
  })

  it('hides every status action for a closed goal the server offers nothing for', async () => {
    getGoal.mockResolvedValue(
      makeGoalDetail({ status: 'CLOSED_WITH_RESULT', available_operations: [] }),
    )
    renderWithProviders(<GoalDetailPage />)

    expect(await screen.findByText(t('goals.detail.readOnlyNotice'))).toBeDefined()
    expect(screen.queryByRole('button', { name: t('goals.detail.action.resume') })).toBeNull()
  })

  it('says the goal is archived instead of read only', async () => {
    getGoal.mockResolvedValue(
      makeGoalDetail({ status: 'CLOSED_WITH_RESULT', archived_at: '2026-09-10T00:00:00' }),
    )
    renderWithProviders(<GoalDetailPage />)

    expect(await screen.findByText(t('goals.detail.archivedNotice'))).toBeDefined()
    expect(screen.queryByText(t('goals.detail.readOnlyNotice'))).toBeNull()
  })
})
