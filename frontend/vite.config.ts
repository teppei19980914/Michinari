// test セクションを型付きで書くため、defineConfig は 'vite' ではなく 'vitest/config' から
// 取り込む（'vite' の UserConfig は test を持たず tsc -b が失敗する）。
import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    // `schedule-gantt-shared`（npm workspaces、D-05）をパッケージ名で importすると、
    // Viteの依存最適化が本体とは別にReactを解決し、2つ目のReactのdispatcherがnullのまま
    // フックが呼ばれて`useState`等が例外を投げることがある（単位6のデグレ確認で発覚。
    // `ScheduleGrid.tsx`がpackages側の`useViewportWidthRem`を使うため影響した）。
    dedupe: ['react', 'react-dom'],
  },
  server: {
    proxy: {
      // バックエンドの既定ポート（app_setting: server.port、backend/app/init/seed_data.py）。
      '/api': 'http://127.0.0.1:8100',
    },
  },
  test: {
    // コンポーネントの描画テスト（@testing-library/react）にDOMが要るため jsdom を使う。
    // 純粋関数のテストも同じ環境で問題なく動くため、ファイルごとの切り替えはしない。
    environment: 'jsdom',
    globals: true,
    coverage: {
      provider: 'v8',
      reporter: ['text', 'json-summary'],
      // includeは「計測対象の絞り込み」ではなく「どのテストからも読み込まれないファイルを
      // 対象へ追加する」設定である（テスト中に読み込まれたファイルは常に計測される）。
      // src/**/*.ts を挙げているのは、テストを書き忘れた判定ロジックが 0% として表に
      // 現れるようにするため。計測したくないものは exclude 側に書く。
      // 分岐は .ts の純粋関数へ切り出すのが基本方針（CODING_RULES.md テストカバレッジ、
      // features/goal/closeGoalConfirm.ts が典型）だが、確認モーダルのように「押した結果
      // 何が送信されるか」まで含めて守りたい .tsx はテストを書いて100%まで到達させる。
      include: [
        'src/**/*.ts',
        'src/features/goal/CloseGoalModal.tsx',
        'src/features/goal/DeleteArchivedGoalModal.tsx',
        // 記録画面改善タスク2026-09-17で追加。前回の記録ヒント・ゼロ記録確認モーダルは
        // *Fields.tsx/*SummaryList.tsxの除外に当たらない新規部品のため明示的に含める
        // （CloseGoalModal.tsxと同じ方針。押した結果どうなるかまで含めて守りたい）。
        'src/features/record/PreviousEntryHint.tsx',
        'src/features/record/ZeroRecordButton.tsx',
        // 目標詳細のタブ群。いずれも「送信内容を決める判定」を持つため除外せず100%まで書く
        // （Phase 35。方針は OPERATIONS.md「フロントエンドのテストとカバレッジ」参照）。
        'src/features/goal/BasicInfoTab.tsx',
        'src/features/goal/BookTab.tsx',
        'src/features/goal/LoadProfileTab.tsx',
        'src/features/goal/MaterialsTab.tsx',
        'src/features/goal/ResourceAllocationTab.tsx',
        'src/features/goal/SubjectsTab.tsx',
        'src/features/goal/WorkAssignmentTab.tsx',
        'src/features/goal/WorkReportTab.tsx',
        'src/components/Toast.tsx',
        // ダッシュボードの表示部品。送信は行わないが、目標種別ごとに出す指標が異なり
        // （資格試験＝計画管理、読書・仕事＝記録の継続）、取り違えても数字が並ぶため
        // 画面を見ても気づけない。種別ごとの出し分けをテストで固定する（Phase 35）。
        'src/features/dashboard/GoalCardList.tsx',
        'src/features/dashboard/StatsSummary.tsx',
        'src/features/dashboard/TodayMessage.tsx',
        'src/features/dashboard/TodayQuotaSection.tsx',
        'src/features/dashboard/TodayStatusSection.tsx',
        'src/features/dashboard/WarningBanner.tsx',
        // 1関数100行の上限（CODING_RULES.md「保守性（複雑度）」）への対応で、上記のタブや
        // 画面（src/pages/**）から切り出した表示部品（Phase 36）。切り出し元が100%だったものを
        // 分割しただけで計測面積が減るのは本末転倒のため、いずれも100%まで到達させる。
        // StudyLogCard.tsx だけは切り出し元（features/record/*Fields.tsx）が除外側にあるが、
        // 品質指標の方式で入力欄の形が3通りに変わり、取り違えても画面では気づけないため含める。
        'src/features/calendar/CalendarHeader.tsx',
        'src/features/calendar/ReportTypeChoiceModal.tsx',
        'src/features/data/BackupList.tsx',
        'src/features/data/DataActionsCard.tsx',
        'src/features/export/ExportSelectionCard.tsx',
        'src/features/export/ExportSummaryCard.tsx',
        'src/features/export/RetrospectiveSection.tsx',
        'src/features/goal/ExamResultFields.tsx',
        'src/features/goal/MaterialCard.tsx',
        'src/features/goal/MaterialFormFields.tsx',
        'src/features/goal/SlotAllocationTable.tsx',
        'src/features/goal/SubjectFormFields.tsx',
        'src/features/goal/WorkReportForm.tsx',
        'src/features/record/DailyRecordChatHistories.tsx',
        'src/features/record/StudyLogCard.tsx',
        'src/features/resource/SlotFormFields.tsx',
        // 祝日の収録範囲表示・手動取込み（開発Todo_スケジュール・ガントチャート_v1.1.md
        // D-46）。取込み成功/失敗の分岐と収録範囲の出し分けを持つため同じ方針で含める。
        'src/features/resource/DayTypeDefaultsCard.tsx',
        'src/features/settings/AiAssistantFields.tsx',
        'src/features/settings/AiAuthStatusCard.tsx',
        // 診断ログのエクスポート（Phase40）。期間の決定（プリセット/手動入力）と
        // ローディング・エラー分岐を持つため、他の確認モーダル・タブ類と同じ方針で含める。
        'src/features/systemInfo/LogExportSection.tsx',
        // 本棚（Phase41）。読了/中断の出し分け・アーカイブ操作の確認ダイアログを持つため
        // 同じ方針で含める。
        'src/features/bookshelf/BookSpineCard.tsx',
        'src/features/bookshelf/BookInfoTab.tsx',
        'src/features/bookshelf/BookShelfSection.tsx',
        // 添付ファイル機能（開発Todo_添付ファイル機能_v1.0）。どのファイルが選択されて
        // 送信されるかを決める部品のため、同じ方針で含める。
        'src/features/attachment/AttachmentPicker.tsx',
        // ふりかえりまとめ・共有カード（開発Todo「まとめと共有カード」v1.0）。期間の決定・
        // 表示トグル・AI未設定時の分岐・保存/コピー操作の有効無効を持つため同じ方針で含める。
        'src/features/summaryCard/SummaryCardPreview.tsx',
        'src/features/summaryCard/SummaryCardSection.tsx',
        // 単語帳（開発Todo_単語帳_v1.0 要件A）。CRUD・一括登録・出題判定の送信内容を
        // 決める部品のため、既存のタブ・フォーム類と同じ方針で含める。
        'src/features/vocab/VocabCardList.tsx',
        'src/features/vocab/VocabCardAddPanel.tsx',
        'src/features/vocab/VocabBulkImportPanel.tsx',
        'src/features/vocab/VocabQuizSetupForm.tsx',
        'src/features/vocab/VocabQuizQuestionView.tsx',
        'src/features/vocab/VocabQuizSummaryView.tsx',
      ],
      exclude: [
        'src/**/*.test.ts',
        'src/**/*.test.tsx',
        // 描画テストの共通基盤（Provider で包む処理）。テストから常に読み込まれるため
        // include に挙げなくても計測対象に入ってしまうが、production へ出るコードではなく
        // テストコードの一部であるため除外する。
        'src/test/**',
        // 画面単位の描画テスト（DailyReportPage.test.tsx / DailyReportViewPage.test.tsx）が
        // 読み込む画面本体と入力欄。入力ハンドラを多数持つこれらを100%にするのは現実的で
        // ないため除外し、振る舞いの回帰検知は描画テストが、網羅率は判定ロジックを
        // 切り出した.ts側が担う。
        // ディレクトリ丸ごとではなく列挙するのは、features/record/ に置いた判定を含む.tsx
        // （CategoryReportSection.tsx）まで黙って計測外になるのを防ぐため。
        'src/pages/**/*.tsx',
        'src/features/record/*Fields.tsx',
        'src/features/record/*SummaryList.tsx',
        'src/features/record/ChatPanel.tsx',
        'src/features/record/CommentSection.tsx',
        'src/features/record/GoalTabBar.tsx',
        // 自動生成（openapi-typescript）。手で直さないため対象外。
        'src/types/**',
        // 型のみ・定数のみで分岐を持たないファイル。値を並べているだけの
        // errorCodes.ts・goalCategories.ts が該当する。queryKeys.ts（キャッシュキー）と
        // routes.ts（画面遷移パス）は値を組み立てる関数を持ち、崩れても型検査で表に出ない
        // （どちらも string）ため除外しない（Phase 33 の横展開チェックで判明）。
        'src/constants/errorCodes.ts',
        'src/constants/goalCategories.ts',
        // src/locales/ は除外しない。ja.json は文言のみだが include（src/**/*.ts）に一致
        // しないため自然に対象外となり、分岐（キー未解決時のフォールバック・{{var}}置換）を
        // 持つ t.ts だけが計測される。
        // エンドポイント単位のAPIラッパ。分岐を持たず、実通信なしでは意味のある検証に
        // ならないため対象外とする。同じ src/api/ でも client.ts は通信失敗の NETWORK_ERROR
        // への変換・204の扱い・エラーコードの既定値・未登録コードのフォールバックという分岐を
        // 持ち、全画面のエラー表示がここを通るため計測する。ディレクトリ丸ごとの除外にしない
        // のは、判定を含むファイルが黙って計測外になるのを防ぐため（features/record/ と同じ）。
        'src/api/!(client).ts',
        // Reactフック。renderHookで直接テストすること自体は可能（2026-09-19に誤りと判明し
        // OPERATIONS.md「フロントエンドのテストとカバレッジ」を訂正済み）だが、薄いラッパー
        // （useQuery/useMutationをそのまま返すだけ等）まで一律100%を求めると割に合わないため、
        // 閾値（集計値100%）の対象からは外す。非自明な分岐を持つフックは直接テストを書くが、
        // カウントはされない（OPERATIONS.md参照）。
        'src/**/use*.ts',
        // ブラウザAPI（document / URL.createObjectURL）に直接依存し、同じ理由で対象外。
        'src/utils/downloadBlob.ts',
      ],
      thresholds: {
        // 判定ロジック層は分岐まで100%を維持する（例外処理を除きカバレッジ100%を目指す方針）。
        lines: 100,
        branches: 100,
        functions: 100,
        statements: 100,
      },
    },
  },
})
