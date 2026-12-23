import { useParams } from 'react-router-dom'
import { t } from '../locales/t'
import { apiErrorMessage } from '../api/client'
import { StudyLogSummaryList } from '../features/record/StudyLogSummaryList'
import { ReadingLogSummaryList } from '../features/record/ReadingLogSummaryList'
import { WorkLogSummaryList } from '../features/record/WorkLogSummaryList'
import { DiaryEntrySummaryList } from '../features/record/DiaryEntrySummaryList'
import { CommentSection } from '../features/record/CommentSection'
import { TodayVocabSuggestionsCard } from '../features/vocab/TodayVocabSuggestionsCard'
import { AddVocabTermButton } from '../features/vocab/AddVocabTermButton'
import {
  resolveExamGoalIdForVocab,
  selectDiaryEntriesEligibleForVocabSuggestions,
} from '../features/vocab/vocabSuggestionEligibility'
import { GoalTabBar } from '../features/record/GoalTabBar'
import { useGoalReportTabs } from '../features/record/useGoalReportTabs'
import { useDailyRecordQueries } from '../features/record/useDailyRecordQueries'
import {
  buildBookLabels,
  buildMaterialLabels,
  buildWorkAssignmentLabels,
} from '../features/record/summaryLabels'
import { filterWrittenDiaryEntries } from '../features/record/diaryForm'
import { resolveDailyReportViewSections } from '../features/record/dailyReportViewSections'
import { resolveDailyReportViewGuard } from '../features/record/resolveDailyReportViewGuard'
import { DailyRecordChatHistories } from '../features/record/DailyRecordChatHistories'

/** SC-08 日次報告閲覧（仕様書6.7）。実績・日記は読み取り専用、コメントのみ追加・修正・削除
 * が可能。カレンダーから「進捗のみ登録済かつ2日以上前」を選んだ場合もこの画面を再利用する
 * （日記・対話はデータが無ければ自然に非表示になるため、報告済/進捗のみのどちらにも対応する）。
 * コメント機能（CommentSection）は進捗のみ登録済の記録にも表示する。仕様書6.7はコメントを
 * 報告済（SC-08）の文脈で説明しているが、record_stateによらずコメント可否を区別する記載は
 * なく、バックエンドのadd_comment（record_service.py）もrecord_stateを問わず許可している
 * ため、この画面を開けるあらゆる記録に対して一貫して提供する。
 *
 * 着手中の目標が2件以上ある場合、日次報告画面（DailyReportPage）と同じ目標タブで表示対象を
 * 切り替えられる（仕様変更2026-09-05）。コメントは日次記録単位（カテゴリを問わない）のため
 * タブ切り替えの影響を受けず常に表示する。 */
export function DailyReportViewPage() {
  const { date } = useParams<{ date: string }>()
  const targetDate = date as string

  const {
    record: recordQuery,
    examMaterials: examMaterialsQuery,
    readingBooks: readingBooksQuery,
    workAssignments: workAssignmentsQuery,
    goals: goalsQuery,
  } = useDailyRecordQueries(targetDate)
  const { reportableGoals, showGoalSelector, selectedGoalId, setSelectedGoalId, selectedGoal } =
    useGoalReportTabs(goalsQuery.data ?? [])

  // 表示状態（ローディング/エラー/表示可）の判定はresolveDailyReportViewGuardへ集約している。
  // 全フックの呼び出しが済んだ後で評価する必要があるため、ここで呼ぶ。
  const guard = resolveDailyReportViewGuard({
    record: recordQuery,
    examMaterials: examMaterialsQuery,
    readingBooks: readingBooksQuery,
    workAssignments: workAssignmentsQuery,
    goals: goalsQuery,
  })
  if (guard.kind === 'LOADING') {
    return <p className="p-6 text-sm text-text-faint">{t('common.loading')}</p>
  }
  if (guard.kind === 'ERROR') {
    return <p className="p-6 text-sm text-danger-text">{apiErrorMessage(guard.error)}</p>
  }

  const record = guard.record
  const diaryEntries = filterWrittenDiaryEntries(record.diary_entries)
  const materialLabels = buildMaterialLabels(examMaterialsQuery.data ?? [])
  const bookLabels = buildBookLabels(readingBooksQuery.data ?? [])
  const workAssignmentLabels = buildWorkAssignmentLabels(workAssignmentsQuery.data ?? [])
  const sections = resolveDailyReportViewSections({
    record,
    diaryEntries,
    goalTabs: { showGoalSelector, selectedGoal },
  })
  // 単語帳への用語提案・手動追加（開発Todo_単語帳_v1.0 要件D）の対象EXAM目標ID集合。
  const examGoalIds = new Set(
    (goalsQuery.data ?? [])
      .filter((goal) => goal.category === 'EXAM' && goal.status === 'ACTIVE')
      .map((goal) => goal.id),
  )
  const examGoalId = resolveExamGoalIdForVocab({ selectedGoal, diaryEntries, examGoalIds })

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-4 p-4">
      <h1 className="text-xl font-semibold text-text-primary">
        {t('dailyReportView.title', { date: targetDate })}
      </h1>

      {showGoalSelector && (
        <GoalTabBar
          goals={reportableGoals}
          selectedGoalId={selectedGoalId}
          onSelect={setSelectedGoalId}
        />
      )}

      {sections.showExamSection && (
        <section className="flex flex-col gap-2">
          <h2 className="font-medium text-text-primary">{t('dailyReportView.studyLog.title')}</h2>
          <StudyLogSummaryList studyLogs={record.study_logs} materialLabels={materialLabels} />
        </section>
      )}

      {sections.showReadingSection && (
        <section className="flex flex-col gap-2">
          <h2 className="font-medium text-text-primary">{t('dailyReportView.readingLog.title')}</h2>
          <ReadingLogSummaryList readingLogs={record.reading_logs} bookLabels={bookLabels} />
        </section>
      )}

      {sections.showWorkSection && (
        <section className="flex flex-col gap-2">
          <h2 className="font-medium text-text-primary">{t('dailyReportView.workLog.title')}</h2>
          <WorkLogSummaryList
            workLogs={record.work_logs}
            workAssignmentLabels={workAssignmentLabels}
          />
        </section>
      )}

      {sections.showDiarySection && <DiaryEntrySummaryList diaryEntries={diaryEntries} />}

      {sections.showExamSection &&
        selectDiaryEntriesEligibleForVocabSuggestions(diaryEntries, examGoalIds).map((entry) => (
          <TodayVocabSuggestionsCard
            key={entry.goal_id}
            goalId={entry.goal_id}
            recordDate={targetDate}
          />
        ))}

      {sections.showExamSection && examGoalId !== null && (
        <AddVocabTermButton goalId={examGoalId} />
      )}

      <DailyRecordChatHistories histories={sections.chatHistories} />

      <CommentSection targetDate={targetDate} comments={record.comments} />
    </div>
  )
}
