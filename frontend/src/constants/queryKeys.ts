import type { Granularity } from '../api/analytics'

/** 仕事目標の定期報告の種別（月次／半期）。クエリキーの一部になるためここに置く。 */
export type WorkReportKind = 'monthly' | 'semiannual'

/**
 * TanStack Query のキャッシュキー（CODING_RULES.md 置き場所ルール「コード上の名前」）。
 *
 * 取得（useQuery）と無効化（invalidateQueries）は必ず同じキーを指す必要があり、文字列を
 * 各画面へ直接書くと、片方だけ書き換えて「更新したのに古い値が残る」不具合になる。実際に
 * 96箇所へ散在していたため1箇所へ集約する。
 *
 * **前方一致に依存している組み合わせ**（キーを変えるときはセットで確認する）。
 * TanStack Query の `invalidateQueries` は指定したキーで始まるクエリをすべて無効化する。
 * - `calendar()` の無効化で `calendarRange()` も無効化される
 * - `retrospective()` の無効化で `retrospectiveView()` も無効化される
 * - `workReport()` の無効化で `workReportPeriod()` も無効化される
 * この関係を壊さないため、長いキーは必ず短いキーと同じ要素から始める。
 */
export const QUERY_KEYS = {
  // --- ヘルプAIアシスタント（Phase43）---
  helpAssistantLimits: () => ['help-assistant', 'limits'] as const,

  // --- 目標相談チャット（S09で導入、S10で履歴を追加、S11で会話を追加）---
  goalConsultationLimits: (goalId: number) => ['goal-consultation', 'limits', goalId] as const,
  goalConsultationHistory: (goalId: number) => ['goal-consultation', 'history', goalId] as const,
  goalConsultationConversations: (goalId: number) =>
    ['goal-consultation', 'conversations', goalId] as const,

  // --- 添付ファイル（開発Todo_添付ファイル機能_v1.0、goal非依存の共通プール）---
  attachments: () => ['attachments'] as const,
  attachmentLimits: () => ['attachments', 'limits'] as const,

  // --- 目標 ---
  goals: () => ['goals'] as const,
  /** goalIdがnullを取りうるのは、目標が未選択の間だけ`enabled: false`で待機する
   * 呼び出し（CalendarPageの目標詳細）があるため。選択後は同じキーで取得に切り替わる。 */
  goal: (goalId: number | null) => ['goal', goalId] as const,
  goalSlotAllocations: (goalId: number) => ['goal-slot-allocations', goalId] as const,
  goalRoadmap: (goalId: number) => ['goal-roadmap', goalId] as const,
  /** 分析画面「節目の記録」一覧（開発Todo_節目のお祝い_v1.0）。未お祝いの節目はTanStack
   * Queryのキャッシュを経由せず都度取得するため（useMilestoneCelebrationQueue）、
   * 対応するキーは無い。 */
  goalMilestones: (goalId: number) => ['goal-milestones', goalId] as const,
  materialSlotCheck: (materialId: number) => ['material-slot-check', materialId] as const,
  examTemplates: () => ['exam-templates'] as const,
  /** スケジュールタブ（開発Todo_スケジュール・ガントチャート_v1.1、単位3）。 */
  schedule: (goalId: number) => ['schedule', goalId] as const,

  // --- 日次記録 ---
  record: (targetDate: string) => ['record', targetDate] as const,
  quota: (targetDate: string) => ['quota', targetDate] as const,
  scheduleItemsForReport: (targetDate: string) =>
    ['scheduleItemsForReport', targetDate] as const,
  scheduleItemsHistoryForReport: (targetDate: string) =>
    ['scheduleItemsHistoryForReport', targetDate] as const,
  today: () => ['today'] as const,
  dashboard: () => ['dashboard'] as const,
  dailyMessage: () => ['daily-message'] as const,
  activeReadingBooks: () => ['activeReadingBooks'] as const,
  completedReadingBooks: () => ['completedReadingBooks'] as const,
  activeWorkAssignments: () => ['activeWorkAssignments'] as const,
  /** 「前回はこう書いていました」ヒント（記録画面改善タスク2026-09-17）。 */
  previousDiary: (targetDate: string, goalId: number) =>
    ['previous-diary', targetDate, goalId] as const,
  previousReadingLog: (targetDate: string, bookId: number) =>
    ['previous-reading-log', targetDate, bookId] as const,
  previousWorkLog: (targetDate: string, workAssignmentId: number) =>
    ['previous-work-log', targetDate, workAssignmentId] as const,

  // --- カレンダー（calendar が calendarRange の前方一致になる） ---
  calendar: () => ['calendar'] as const,
  calendarRange: (dateFrom: string, dateTo: string) => ['calendar', dateFrom, dateTo] as const,

  // --- 分析 ---
  analyticsBaselines: (goalId: number) => ['analytics', 'baselines', goalId] as const,
  analyticsForecast: (goalId: number) => ['analytics', 'forecast', goalId] as const,
  analyticsGantt: (goalId: number) => ['analytics', 'gantt', goalId] as const,
  analyticsGrowthDescriptions: (goalId: number) =>
    ['analytics', 'growth-descriptions', goalId] as const,
  analyticsProgress: (goalId: number) => ['analytics', 'progress', goalId] as const,
  analyticsQuality: (goalId: number, granularity: Granularity) =>
    ['analytics', 'quality', goalId, granularity] as const,
  analyticsReadingLogs: (goalId: number) => ['analytics', 'reading-logs', goalId] as const,
  analyticsSpeed: (goalId: number) => ['analytics', 'speed', goalId] as const,
  analyticsWorkLogs: (goalId: number) => ['analytics', 'work-logs', goalId] as const,
  analyticsQuizAccuracy: (goalId: number) => ['analytics', 'quiz-accuracy', goalId] as const,
  analyticsMood: (goalId: number) => ['analytics', 'mood', goalId] as const,
  recapThemes: (goalId: number) => ['recapThemes', goalId] as const,
  recapTheme: (themeId: number) => ['recapTheme', themeId] as const,
  todayQuiz: (goalId: number) => ['todayQuiz', goalId] as const,

  // --- 単語帳（開発Todo_単語帳_v1.0 要件A。vocabCardsがvocabCardsFilteredの前方一致になる）---
  vocabDecks: (goalId: number) => ['vocab-decks', goalId] as const,
  vocabDeck: (deckId: number) => ['vocab-deck', deckId] as const,
  vocabCards: (deckId: number) => ['vocab-cards', deckId] as const,
  vocabCardsFiltered: (deckId: number, filter: string, sort: string, cardType: string = 'ALL') =>
    ['vocab-cards', deckId, filter, sort, cardType] as const,
  //（開発Todo_単語帳_v1.0 要件D。日次報告の日記からの用語提案）
  vocabTermSuggestions: (goalId: number, recordDate: string) =>
    ['vocab-term-suggestions', goalId, recordDate] as const,

  // --- 振り返り（retrospective が retrospectiveView の前方一致になる） ---
  retrospective: (goalId: number) => ['retrospective', goalId] as const,
  retrospectiveView: (goalId: number, anonymize: boolean) =>
    ['retrospective', goalId, anonymize] as const,
  knowledgeExportProgress: (goalId: number) => ['knowledgeExportProgress', goalId] as const,
  /** ふりかえりまとめ・共有カード（開発Todo「まとめと共有カード」v1.0）。期間を変えると
   * 再取得が必要なため、キーへ期間を含める。 */
  summaryCard: (goalId: number, dateFrom: string, dateTo: string) =>
    ['summaryCard', goalId, dateFrom, dateTo] as const,

  // --- 仕事目標の定期報告（workReport が workReportPeriod の前方一致になる） ---
  workReport: (kind: WorkReportKind, goalId: number) => ['workReport', kind, goalId] as const,
  workReportPeriod: (kind: WorkReportKind, goalId: number, period: string) =>
    ['workReport', kind, goalId, period] as const,

  // --- 仕事目標のチームメンバー・AI評価レポート ---
  // メンバー自体はWorkAssignmentRead.membersに埋め込まれているため専用キーを持たず、
  // goal()・activeWorkAssignments()の無効化のみで両画面（目標詳細・日次報告）へ伝播する
  // （要件定義書6.11「同期」）。
  workEvaluationReports: (goalId: number, memberId?: number) =>
    ['workEvaluationReports', goalId, memberId] as const,

  // --- リソース設定 ---
  resourceSlots: () => ['resource-slots'] as const,
  resourceAllocation: () => ['resource-allocation'] as const,
  dayTypeDefaults: () => ['day-type-defaults'] as const,
  dayBoundaryHour: () => ['day-boundary-hour'] as const,
  holidayTreatAsBuffer: () => ['holiday-treat-as-buffer'] as const,
  /** 祝日（D-46の年範囲表示は引数なし、スケジュールタブのガント〈D-45〉は期間指定で呼ぶ）。 */
  holidayCoverage: (dateFrom?: string, dateTo?: string) =>
    ['holiday-coverage', dateFrom ?? null, dateTo ?? null] as const,

  // --- 設定・システム ---
  settings: () => ['settings'] as const,
  systemInfo: () => ['systemInfo'] as const,
  backups: () => ['backups'] as const,
  aiStatus: () => ['ai-status'] as const,
  aiAssistants: () => ['ai-assistants'] as const,
  promptTemplates: () => ['prompt-templates'] as const,

  // --- Web公開機能（開発Todo_Web公開_v1.0 単位4）---
  publishConnection: () => ['publish-connection'] as const,
  publishTargets: () => ['publish-targets'] as const,
  publishHistory: () => ['publish-history'] as const,
  publishTargetsForGoal: (goalId: number) => ['publish-targets-for-goal', goalId] as const,
} as const
