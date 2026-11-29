import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Outlet, Route, createBrowserRouter, createRoutesFromElements, RouterProvider } from 'react-router-dom'
import { ROUTE_PATTERNS } from './constants/routes'
import { ToastProvider } from './components/Toast'
import { ErrorBoundary } from './components/ErrorBoundary'
import { GlobalNav } from './components/GlobalNav'
import { LoadingOverlay } from './components/LoadingOverlay'
import { ThemeProvider } from './components/ThemeProvider'
import { HeaderVisibilityProvider } from './components/HeaderVisibilityProvider'
import { DailyReportDraftProvider } from './features/record/dailyReportDraftStore'
import { DashboardPage } from './pages/DashboardPage'
import { WelcomePage } from './pages/WelcomePage'
import { GoalsListPage } from './pages/GoalsListPage'
import { AttachmentManagementPage } from './pages/AttachmentManagementPage'
import { ExamGoalWizardPage } from './pages/ExamGoalWizardPage'
import { GoalDetailPage } from './pages/GoalDetailPage'
import { RecapThemeDetailPage } from './pages/RecapThemeDetailPage'
import { QuizPage } from './pages/QuizPage'
import { VocabHomePage } from './pages/VocabHomePage'
import { VocabDeckRedirectPage } from './pages/VocabDeckRedirectPage'
import { VocabGoalQuizRedirectPage } from './pages/VocabGoalQuizRedirectPage'
import { VocabQuizPage } from './pages/VocabQuizPage'
import { ExamResultPage } from './pages/ExamResultPage'
import { KnowledgeExportPage } from './pages/KnowledgeExportPage'
import { ResourceSettingsPage } from './pages/ResourceSettingsPage'
import { SettingsPage } from './pages/SettingsPage'
import { PublishSettingsPage } from './pages/PublishSettingsPage'
import { DataManagementPage } from './pages/DataManagementPage'
import { SystemInfoPage } from './pages/SystemInfoPage'
import { CalendarPage } from './pages/CalendarPage'
import { DailyReportPage } from './pages/DailyReportPage'
import { ProgressOnlyPage } from './pages/ProgressOnlyPage'
import { DailyReportViewPage } from './pages/DailyReportViewPage'
import { AnalyticsPage } from './pages/AnalyticsPage'
import { HelpPage } from './pages/HelpPage'
import { BookshelfPage } from './pages/BookshelfPage'
import { BookDetailPage } from './pages/BookDetailPage'
import { HelpAssistantLauncher } from './features/helpAssistant/HelpAssistantLauncher'

const queryClient = new QueryClient()

/** 全画面共通のレイアウト（グローバルナビゲーション、日次報告/進捗のみ登録の下書き保持）。
 *
 * DailyReportDraftProviderをルータより上位（各ページの外側）に置くのは、SC-06/SC-07の
 * 下書きをページのマウント状態に関わらず保持するため（記録画面改善タスク2026-09-17）。
 * 別画面へ移動して戻っても、Providerがアンマウントされない限り下書きが残る。詳細は
 * features/record/dailyReportDraftStore.tsx を参照。
 *
 * GlobalNavをfixed化した分（UIリッチ化、スクロール連動開閉）、Outletをpadding-topで
 * 追従させる。GlobalNavのfixed化とこのpaddingは必ず同時に変更すること（片方だけ先行させると
 * 全画面でコンテンツの先頭がヘッダーに隠れる）。 */
function Layout() {
  return (
    <HeaderVisibilityProvider>
      <DailyReportDraftProvider>
        <GlobalNav />
        <div className="pt-[var(--global-nav-height)]">
          <Outlet />
        </div>
        <HelpAssistantLauncher />
      </DailyReportDraftProvider>
    </HeaderVisibilityProvider>
  )
}

const router = createBrowserRouter(
  createRoutesFromElements(
    <Route element={<Layout />}>
      <Route path={ROUTE_PATTERNS.dashboard} element={<DashboardPage />} />
      <Route path={ROUTE_PATTERNS.welcome} element={<WelcomePage />} />
      <Route path={ROUTE_PATTERNS.goals} element={<GoalsListPage />} />
      <Route path={ROUTE_PATTERNS.goalNewExam} element={<ExamGoalWizardPage />} />
      <Route path={ROUTE_PATTERNS.goalDetail} element={<GoalDetailPage />} />
      <Route path={ROUTE_PATTERNS.recapTheme} element={<RecapThemeDetailPage />} />
      <Route path={ROUTE_PATTERNS.quiz} element={<QuizPage />} />
      <Route path={ROUTE_PATTERNS.vocab} element={<VocabHomePage />} />
      <Route path={ROUTE_PATTERNS.vocabDeck} element={<VocabDeckRedirectPage />} />
      <Route path={ROUTE_PATTERNS.vocabGoalQuiz} element={<VocabGoalQuizRedirectPage />} />
      <Route path={ROUTE_PATTERNS.vocabQuiz} element={<VocabQuizPage />} />
      <Route path={ROUTE_PATTERNS.goalExport} element={<KnowledgeExportPage />} />
      <Route path={ROUTE_PATTERNS.goalResult} element={<ExamResultPage />} />
      <Route path={ROUTE_PATTERNS.attachments} element={<AttachmentManagementPage />} />
      <Route path={ROUTE_PATTERNS.bookshelf} element={<BookshelfPage />} />
      <Route path={ROUTE_PATTERNS.bookDetail} element={<BookDetailPage />} />
      <Route path={ROUTE_PATTERNS.resources} element={<ResourceSettingsPage />} />
      <Route path={ROUTE_PATTERNS.calendar} element={<CalendarPage />} />
      <Route path={ROUTE_PATTERNS.analytics} element={<AnalyticsPage />} />
      <Route path={ROUTE_PATTERNS.settings} element={<SettingsPage />} />
      <Route path={ROUTE_PATTERNS.settingsData} element={<DataManagementPage />} />
      <Route path={ROUTE_PATTERNS.settingsSystemInfo} element={<SystemInfoPage />} />
      <Route path={ROUTE_PATTERNS.settingsPublish} element={<PublishSettingsPage />} />
      <Route path={ROUTE_PATTERNS.dailyReport} element={<DailyReportPage />} />
      <Route path={ROUTE_PATTERNS.dailyReportProgress} element={<ProgressOnlyPage />} />
      <Route path={ROUTE_PATTERNS.dailyReportView} element={<DailyReportViewPage />} />
      <Route path={ROUTE_PATTERNS.help} element={<HelpPage />} />
    </Route>,
  ),
)

export function App() {
  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <ThemeProvider>
          <ToastProvider>
            <RouterProvider router={router} />
            <LoadingOverlay />
          </ToastProvider>
        </ThemeProvider>
      </QueryClientProvider>
    </ErrorBoundary>
  )
}
