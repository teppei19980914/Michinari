import { useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { t } from '../locales/t'
import { ROUTES } from '../constants/routes'
import { Button } from '../components/Button'
import { Modal } from '../components/Modal'
import { Tooltip } from '../components/Tooltip'
import { useToast } from '../components/toastContext'
import { ApiError, apiErrorMessage } from '../api/client'
import {
  activateGoal,
  getGoal,
  pauseGoal,
  resumeGoal,
  type GoalDetailRead,
} from '../api/goals'
import { BasicInfoTab } from '../features/goal/BasicInfoTab'
import { GoalRoadmapTab } from '../features/goal/GoalRoadmapTab'
import { SubjectsTab } from '../features/goal/SubjectsTab'
import { MaterialsTab } from '../features/goal/MaterialsTab'
import { ResourceAllocationTab } from '../features/goal/ResourceAllocationTab'
import { LoadProfileTab } from '../features/goal/LoadProfileTab'
import { VocabDeckWordsTab } from '../features/vocab/VocabDeckWordsTab'
import { GoalConsultationTab } from '../features/goalConsultation/GoalConsultationTab'
import { BookTab } from '../features/goal/BookTab'
import { WorkAssignmentTab } from '../features/goal/WorkAssignmentTab'
import { WorkReportTab } from '../features/goal/WorkReportTab'
import { WorkEvaluationReportTab } from '../features/goal/WorkEvaluationReportTab'
import { GoalEndModal, type GoalEndKind } from '../features/goal/GoalEndModal'
import { PauseConfirmModal } from '../features/goal/PauseConfirmModal'
import { ScheduleTab } from '../features/schedule/ScheduleTab'
import { ERROR_CODES } from '../constants/errorCodes'
import { resolveByGoalCategory } from '../features/goal/goalCategoryVariant'
import { hasOperation, isClosedGoalStatus } from '../features/goal/goalStatus'
import { QUERY_KEYS } from '../constants/queryKeys'

const EXAM_TABS = [
  {
    key: 'basicInfo',
    labelKey: 'goals.detail.tabs.basicInfo',
    tooltipKey: 'goals.detail.tabTooltips.basicInfo',
  },
  {
    key: 'roadmap',
    labelKey: 'goals.detail.tabs.roadmap',
    tooltipKey: 'goals.detail.tabTooltips.roadmap',
  },
  {
    key: 'subjects',
    labelKey: 'goals.detail.tabs.subjects',
    tooltipKey: 'goals.detail.tabTooltips.subjects',
  },
  {
    key: 'materials',
    labelKey: 'goals.detail.tabs.materials',
    tooltipKey: 'goals.detail.tabTooltips.materials',
  },
  {
    key: 'resourceAllocation',
    labelKey: 'goals.detail.tabs.resourceAllocation',
    tooltipKey: 'goals.detail.tabTooltips.resourceAllocation',
  },
  {
    key: 'loadProfile',
    labelKey: 'goals.detail.tabs.loadProfile',
    tooltipKey: 'goals.detail.tabTooltips.loadProfile',
  },
  {
    key: 'vocab',
    labelKey: 'goals.detail.tabs.vocab',
    tooltipKey: 'goals.detail.tabTooltips.vocab',
  },
  {
    key: 'schedule',
    labelKey: 'goals.detail.tabs.schedule',
    tooltipKey: 'goals.detail.tabTooltips.schedule',
  },
  {
    key: 'goalConsultation',
    labelKey: 'goals.detail.tabs.goalConsultation',
    tooltipKey: 'goals.detail.tabTooltips.goalConsultation',
  },
] as const

/** 読書目標（category=READING）は基本情報＋書籍＋リソース配分の構成とする
 * （仕様書6.2「読書目標（category=READINGの場合）」。試験科目・教材・負荷プロファイルは
 * 表示しない。リソース配分は、読書も自由な時間に行う活動でありスロットを奪い合うため
 * 表示する（要件定義書R-64）。ただし設定は任意で、未設定でも開始できる）。 */
const READING_TABS = [
  {
    key: 'basicInfo',
    labelKey: 'goals.detail.tabs.basicInfo',
    tooltipKey: 'goals.detail.tabTooltips.basicInfoReading',
  },
  {
    key: 'roadmap',
    labelKey: 'goals.detail.tabs.roadmap',
    tooltipKey: 'goals.detail.tabTooltips.roadmap',
  },
  {
    key: 'book',
    labelKey: 'goals.detail.tabs.book',
    tooltipKey: 'goals.detail.tabTooltips.book',
  },
  {
    key: 'resourceAllocation',
    labelKey: 'goals.detail.tabs.resourceAllocation',
    tooltipKey: 'goals.detail.tabTooltips.resourceAllocation',
  },
  {
    key: 'schedule',
    labelKey: 'goals.detail.tabs.schedule',
    tooltipKey: 'goals.detail.tabTooltips.schedule',
  },
  {
    key: 'goalConsultation',
    labelKey: 'goals.detail.tabs.goalConsultation',
    tooltipKey: 'goals.detail.tabTooltips.goalConsultationReading',
  },
] as const

/** 仕事目標（category=WORK）は基本情報＋案件情報＋月次報告＋半期評価の構成とする
 * （仕様書6.2「仕事目標（category=WORKの場合）」、試験科目・教材・リソース配分・
 * 負荷プロファイルは表示しない。読書と異なり、周期的なレポートタブを2つ持つ）。 */
const WORK_TABS = [
  {
    key: 'basicInfo',
    labelKey: 'goals.detail.tabs.basicInfo',
    tooltipKey: 'goals.detail.tabTooltips.basicInfoWork',
  },
  {
    key: 'roadmap',
    labelKey: 'goals.detail.tabs.roadmap',
    tooltipKey: 'goals.detail.tabTooltips.roadmap',
  },
  {
    key: 'workAssignment',
    labelKey: 'goals.detail.tabs.workAssignment',
    tooltipKey: 'goals.detail.tabTooltips.workAssignment',
  },
  {
    key: 'monthlyReport',
    labelKey: 'goals.detail.tabs.monthlyReport',
    tooltipKey: 'goals.detail.tabTooltips.monthlyReport',
  },
  {
    key: 'semiannualReview',
    labelKey: 'goals.detail.tabs.semiannualReview',
    tooltipKey: 'goals.detail.tabTooltips.semiannualReview',
  },
  {
    key: 'evaluationReport',
    labelKey: 'goals.detail.tabs.evaluationReport',
    tooltipKey: 'goals.detail.tabTooltips.evaluationReport',
  },
  {
    key: 'schedule',
    labelKey: 'goals.detail.tabs.schedule',
    tooltipKey: 'goals.detail.tabTooltips.schedule',
  },
  {
    key: 'goalConsultation',
    labelKey: 'goals.detail.tabs.goalConsultation',
    tooltipKey: 'goals.detail.tabTooltips.goalConsultationWork',
  },
] as const

type TabKey =
  | (typeof EXAM_TABS)[number]['key']
  | (typeof READING_TABS)[number]['key']
  | (typeof WORK_TABS)[number]['key']

/** 種別ごとのタブ構成。要素の形が種別で異なるため union で受ける（as constはTabKeyの導出に必要）。 */
type GoalDetailTabs = typeof EXAM_TABS | typeof READING_TABS | typeof WORK_TABS

/** 完了・中断の操作（確認は1回。開発Todo 1-3）。完了後は報告の自動生成と出力画面への移動を行う。 */
function GoalEndActions({
  goal,
  resultsIncomplete,
}: {
  goal: GoalDetailRead
  resultsIncomplete: boolean
}) {
  const navigate = useNavigate()
  const [endKind, setEndKind] = useState<GoalEndKind | null>(null)
  const goalId = goal.id
  const canComplete = hasOperation(goal, 'COMPLETE')
  const canAbandon = hasOperation(goal, 'ABANDON')

  /** 完了の後は出力画面へ移る。報告（資格の総括・読書の読了レポート）は自動で生成せず、
   * 出力画面の生成ボタンを利用者が押したときのみ生成する（利用者方針2026-10-04）。 */
  const handleEndDone = () => {
    if (endKind === 'complete' && goal.category !== 'WORK') {
      navigate(ROUTES.goalExport(goalId))
    }
    setEndKind(null)
  }

  return (
    <>
      <div className="flex flex-wrap gap-2">
        {canComplete && (
          <Button
            variant="secondary"
            disabled={resultsIncomplete}
            onClick={() => setEndKind('complete')}
          >
            {t(`goals.detail.action.complete.${goal.category}`)}
          </Button>
        )}
        {canAbandon && (
          <Button variant="secondary" onClick={() => setEndKind('abandon')}>
            {t(`goals.detail.action.abandon.${goal.category}`)}
          </Button>
        )}
      </div>
      {canComplete && resultsIncomplete && (
        <p className="text-xs text-text-faint">{t('goals.detail.completeDisabledHint')}</p>
      )}
      {endKind !== null && (
        <GoalEndModal
          goalId={goal.id}
          category={goal.category}
          kind={endKind}
          open
          onClose={() => setEndKind(null)}
          onDone={handleEndDone}
        />
      )}
    </>
  )
}

function GoalStatusActions({ goal }: { goal: GoalDetailRead }) {
  const queryClient = useQueryClient()
  const { showApiErrorWithTitle } = useToast()
  const [resumeErrorModalOpen, setResumeErrorModalOpen] = useState(false)
  const [resumeWarnings, setResumeWarnings] = useState<string[]>([])
  const [pauseModalOpen, setPauseModalOpen] = useState(false)
  const goalId = goal.id

  const invalidate = () => queryClient.invalidateQueries({ queryKey: QUERY_KEYS.goal(goalId) })

  // 状態変更の失敗は、操作名を見出しにして表示する（見出し付きエラーは状態変更から広げる。
  // 利用者方針2026-10-04。以降は全画面へ順次広げる）。
  const activateMutation = useMutation({
    mutationFn: () => activateGoal(goalId),
    meta: { overlay: 'saving' },
    onSuccess: invalidate,
    onError: (error) => showApiErrorWithTitle(t('goals.detail.action.activate'), error),
  })
  const pauseMutation = useMutation({
    mutationFn: () => pauseGoal(goalId),
    meta: { overlay: 'saving' },
    onSuccess: () => {
      setPauseModalOpen(false)
      invalidate()
    },
    onError: (error) => showApiErrorWithTitle(t('goals.detail.action.pause'), error),
  })
  const resumeMutation = useMutation({
    mutationFn: () => resumeGoal(goalId),
    meta: { overlay: 'saving' },
    onSuccess: (result) => {
      setResumeWarnings(result.warnings)
      invalidate()
    },
    onError: (error) => {
      if (error instanceof ApiError && error.code === ERROR_CODES.RESOURCE_EXCEEDED) {
        setResumeErrorModalOpen(true)
        return
      }
      showApiErrorWithTitle(t('goals.detail.action.resume'), error)
    },
  })

  // 完了の可否は画面で先に判定する（資格試験は全科目の合否登録が前提。開発Todo 1-3）。
  const resultsIncomplete =
    goal.category === 'EXAM' &&
    goal.exam_subjects.some((subject) => subject.exam_result === null)
  const canActivate = hasOperation(goal, 'ACTIVATE')
  const canPause = hasOperation(goal, 'PAUSE')
  const canResume = hasOperation(goal, 'RESUME')

  return (
    <div className="flex flex-col gap-2">
      <div className="flex flex-wrap gap-2">
        {canActivate && (
          <Button disabled={activateMutation.isPending} onClick={() => activateMutation.mutate()}>
            {t('goals.detail.action.activate')}
          </Button>
        )}
        {canPause && (
          <Button variant="secondary" onClick={() => setPauseModalOpen(true)}>
            {t('goals.detail.action.pause')}
          </Button>
        )}
        {canResume && (
          <Button disabled={resumeMutation.isPending} onClick={() => resumeMutation.mutate()}>
            {t('goals.detail.action.resume')}
          </Button>
        )}
      </div>
      <GoalEndActions goal={goal} resultsIncomplete={resultsIncomplete} />
      {resumeWarnings.length > 0 && (
        <ul className="flex flex-col gap-1 rounded-md border border-warning-border bg-warning-bg p-3 text-sm text-warning-text">
          {resumeWarnings.map((code) => (
            <li key={code}>{t(`goals.resumeWarnings.${code}`)}</li>
          ))}
        </ul>
      )}
      <Modal
        open={resumeErrorModalOpen}
        onClose={() => setResumeErrorModalOpen(false)}
        title={t('goals.detail.action.resume')}
      >
        <p className="text-sm text-text-secondary">{t('goals.detail.resumeError')}</p>
        <div className="mt-4 flex justify-end">
          <Button variant="secondary" onClick={() => setResumeErrorModalOpen(false)}>
            {t('common.action.close')}
          </Button>
        </div>
      </Modal>
      {pauseModalOpen && (
        <PauseConfirmModal
          goalId={goalId}
          open
          onClose={() => setPauseModalOpen(false)}
          onConfirm={() => pauseMutation.mutate()}
          isPending={pauseMutation.isPending}
        />
      )}
    </div>
  )
}

/** SC-03 目標詳細・編集（仕様書6.2）。categoryにより資格試験（5タブ構成）・
 * 読書（基本情報＋書籍の簡略構成）でタブを出し分ける。 */
export function GoalDetailPage() {
  const { goalId: goalIdParam } = useParams<{ goalId: string }>()
  const goalId = Number(goalIdParam)
  // 日次報告・ダッシュボードからのスケジュール修正案の案内リンク（13.8、単位5）が
  // `?tab=schedule`で直接スケジュールタブを開けるようにする。クエリが無い・無効な値の
  // 場合は後段の`activeTab`が基本情報タブへ読み替える。
  const [searchParams] = useSearchParams()
  const [tab, setTab] = useState<TabKey>((searchParams.get('tab') as TabKey) ?? 'basicInfo')

  const goalQuery = useQuery({ queryKey: QUERY_KEYS.goal(goalId), queryFn: () => getGoal(goalId) })

  if (goalQuery.isLoading) {
    return <p className="p-6 text-sm text-text-faint">{t('common.loading')}</p>
  }
  if (goalQuery.isError || !goalQuery.data) {
    return <p className="p-6 text-sm text-danger-text">{apiErrorMessage(goalQuery.error)}</p>
  }

  const goal = goalQuery.data
  const isArchived = goal.archived_at !== null
  const isReadOnly = isClosedGoalStatus(goal.status)
  // 対応表から引くことで、種別を追加したときの記述漏れをtscに検知させる
  // （入れ子三項だと既定分岐で静かに資格試験のタブ構成へ落ちる）。
  // 評価レポートタブは role=EVALUATOR のときのみ表示する（要件定義書6.11）。
  const tabs = resolveByGoalCategory<GoalDetailTabs>(goal.category, {
    EXAM: EXAM_TABS,
    READING: READING_TABS,
    WORK: WORK_TABS,
  }).filter(
    (item) => item.key !== 'evaluationReport' || goal.work_assignment?.role === 'EVALUATOR',
  )
  // 別の目標（category違い）から遷移してきた場合、直前のタブ選択が現在のタブ構成に
  // 存在しないことがあるため、その場合のみ基本情報タブへ読み替える（stateは据え置き、
  // 同一目標内でのタブ切替の挙動には影響させない）。
  const activeTab: TabKey = tabs.some((item) => item.key === tab) ? tab : 'basicInfo'

  // スケジュールタブ表示中だけ幅の制限を外す（D-31）。他のタブの見た目は変えない。
  const containerWidthClassName = activeTab === 'schedule' ? 'max-w-full' : 'max-w-3xl'

  return (
    <div className={`mx-auto flex ${containerWidthClassName} flex-col gap-4 p-4`}>
      <Link to={ROUTES.goals} className="text-sm text-accent hover:underline">
        {t('goals.detail.backToList')}
      </Link>

      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold text-text-primary">{goal.name}</h1>
        {!isArchived && <GoalStatusActions goal={goal} />}
      </div>

      {isArchived ? (
        <p className="rounded-md bg-surface-muted px-3 py-2 text-sm text-text-muted">
          {t('goals.detail.archivedNotice')}
        </p>
      ) : (
        isReadOnly && (
          <p className="rounded-md bg-surface-muted px-3 py-2 text-sm text-text-muted">
            {t('goals.detail.readOnlyNotice')}
          </p>
        )
      )}

      {/* GoalTabBar（目標切替用、UIリッチ化でスクロール連動開閉の対象）とは別の、
          画面内コンテンツ切替用タブ。スクロール連動開閉の対象外（2026-10利用者方針）。 */}
      <div className="flex gap-1 border-b border-border">
        {tabs.map((item) => (
          <Tooltip key={item.key} label={t(item.tooltipKey)}>
            <button
              type="button"
              onClick={() => setTab(item.key)}
              className={`px-3 py-2 text-sm font-medium ${
                activeTab === item.key
                  ? 'border-b-2 border-accent text-accent-muted-text'
                  : 'text-text-faint hover:text-text-secondary'
              }`}
            >
              {t(item.labelKey)}
            </button>
          </Tooltip>
        ))}
      </div>

      <GoalDetailTabContent goal={goal} activeTab={activeTab} isReadOnly={isReadOnly} />
    </div>
  )
}

/** タブ本体の描画切り出し（GoalDetailPage本体が100行制限に収まるよう分割。
 * 分割の境目はタブバーと内容の間で、ロジック自体は変えていない）。 */
function GoalDetailTabContent({
  goal,
  activeTab,
  isReadOnly,
}: {
  goal: GoalDetailRead
  activeTab: TabKey
  isReadOnly: boolean
}) {
  return (
    <>
      {activeTab === 'basicInfo' && <BasicInfoTab goal={goal} readOnly={isReadOnly} />}
      {/* 道のりタブは資格・読書・仕事の3種別で共通のため、goalConsultationと同じ理由で
          カテゴリ別ブロックの外に置く（開発Todo_道のりマップ_v1.0.md §0 U1）。 */}
      {activeTab === 'roadmap' && <GoalRoadmapTab goalId={goal.id} />}
      {/* リソース配分タブは資格試験・読書の2種別で共通のため、カテゴリ別ブロックの外で
          1箇所にまとめる。カテゴリ別ブロックの中に重複して書くと、タブ構成
          （EXAM_TABS/READING_TABS）には追加したのに描画側へ反映し忘れる実装漏れが起きうる
          （実際に読書目標で発生し、タブボタンは出るのに中身が空白になっていた）。 */}
      {(goal.category === 'EXAM' || goal.category === 'READING') &&
        activeTab === 'resourceAllocation' && (
          <ResourceAllocationTab goal={goal} readOnly={isReadOnly} />
        )}
      {goal.category === 'READING' && (
        <>{activeTab === 'book' && <BookTab goal={goal} readOnly={isReadOnly} />}</>
      )}
      {goal.category === 'WORK' && (
        <>
          {activeTab === 'workAssignment' && (
            <WorkAssignmentTab goal={goal} readOnly={isReadOnly} />
          )}
          {activeTab === 'monthlyReport' && <WorkReportTab goalId={goal.id} kind="monthly" />}
          {activeTab === 'semiannualReview' && (
            <WorkReportTab goalId={goal.id} kind="semiannual" />
          )}
          {activeTab === 'evaluationReport' && <WorkEvaluationReportTab goal={goal} />}
        </>
      )}
      {goal.category === 'EXAM' && (
        <>
          {activeTab === 'subjects' && <SubjectsTab goal={goal} readOnly={isReadOnly} />}
          {activeTab === 'materials' && <MaterialsTab goal={goal} readOnly={isReadOnly} />}
          {activeTab === 'loadProfile' && <LoadProfileTab goal={goal} readOnly={isReadOnly} />}
          {/* 単語帳は目標の状態に関わらず常に編集・出題できるため、他タブと異なり
              isReadOnlyを渡さない（開発Todo_単語帳_v1.0 §0 U1）。 */}
          {activeTab === 'vocab' && <VocabDeckWordsTab goalId={goal.id} />}
        </>
      )}
      {/* スケジュールタブは資格・読書・仕事の3種別で共通のため（D-01、開発Todo_スケジュール・
          ガントチャート_v1.1）、roadmap・goalConsultationと同じ理由でカテゴリ別ブロックの
          外に置く。終了した目標はisReadOnlyをそのまま渡す（isClosedGoalStatus、D-04）。 */}
      {activeTab === 'schedule' && <ScheduleTab goalId={goal.id} readOnly={isReadOnly} />}
      {/* 目標相談は資格・読書・仕事の3種別で共通のため（S10、開発Todo v1.1 V1）、
          resourceAllocationと同じ理由でカテゴリ別ブロックの外に置く。 */}
      {activeTab === 'goalConsultation' && (
        <GoalConsultationTab goalId={goal.id} category={goal.category} />
      )}
    </>
  )
}
