## 6. API設計

### 6.1 基本方針

| 項目 | 方針 |
| --- | --- |
| 形式 | REST |
| ベースパス | `/api/v1` |
| 認証 | なし（単一利用者、ローカル動作） |
| 応答形式 | JSON |
| エラー形式 | `{ "error": { "code": "...", "message": "...", "details": [...] } }` |
| 日付形式 | ISO 8601（YYYY-MM-DD） |
| 日時形式 | ISO 8601（タイムゾーン付き） |

### 6.2 エンドポイント一覧

**ダッシュボード**

| メソッド | パス | 概要 |
| --- | --- | --- |
| GET | /dashboard | ダッシュボードに必要な全情報を一括取得 |

初期表示2秒以内という性能要件のため、複数のリソースを個別に取得せず1回の呼び出しで返す。今日の一言はAI応答の待機が発生するため本エンドポイントに含めず、未生成時は null を返して別途 GET /daily-message で取得する。

`has_ever_reported_record`（bool）は、カテゴリを問わず1件でも確定済み(REPORTED)の記録があるかを返す。初回記録バナー（仕様書6.1、S-4 4-2）の非表示条件に用いる。`location.state`のような遷移1回限りの状態ではなく実データで判定するため、この値をここに含めた。

`show_reminder_onboarding_prompt`・`show_reminder_autostart_banner`（bool、開発Todo「リマインド導線」v1.0）は、記録リマインドの到達性案内（仕様書6.1.4）2件の表示条件。`settings_service.resolve_reminder_onboarding_flags`が`app_setting`（`desktop.reminder_onboarding_shown`・`desktop.notification_enabled`・`desktop.launch_at_login`・`desktop.autostart_banner_dismissed`）から都度算出し、保存はしない。

`weekly_digests`（`WeeklyDigestRead`の配列、目標ごとに1件、S-4 4-4）は「先週のまとめ」（仕様書6.1）用の値。直前の月曜始まりの週について、`weekly_summary`（`is_anonymized=false`の版）が既に存在すればその`summary_body`を`ai_summary_text`へ、無ければ`metrics_service.compute_weekly_record_summary`が返す非AI集計（`recorded_days`・`total_minutes`。`total_minutes`は資格試験目標のみ非null）を格納する。AI呼び出しは行わずDBの既存データを読むだけのため、今日の一言と異なり`GET /dashboard`へ含めても初期表示2秒以内の性能要件に影響しない。

目標カード（goal_cards）は`category`を含み、`category=READING`の場合はprogress_rate・remaining_daysを書籍の派生値（ページ進捗・読了目標日までの残日数）で置き換え、forecast_deviation_days・has_warning・has_forced_replanは対象外（null／false）とする。書籍の詳細（残日数・直近記録日・連続記録日数・ページ進捗）は`book`フィールドに`BookRead`をそのまま含める（Phase17実装）。`category=WORK`の場合は、progress_rate・remaining_daysに相当する定量指標を持たないため、着手日からの経過日数・直近記録日・連続記録日数・直近の月次報告有無という軽量な表示に置き換える（読書のDSH-06相当の設計を踏襲、6.2「案件」参照）。forecast_deviation_days・has_warning・has_forced_replanはREADINGと同様に対象外（null／false）とする。

`layout_cards`（`DashboardLayoutCard`の配列、ダッシュボードのカスタマイズ機能、仕様書6.1.8・1.1改87）は、`app_setting`の`dashboard.layout_cards`（5.2参照）をそのまま返す。保存（書き込み）は専用エンドポイントを新設せず、既存の`PATCH /settings`（`dashboard_layout.cards`）を使う。読み出しのみ`GET /dashboard`に含めるのは、本節冒頭の「複数のリソースを個別に取得せず1回の呼び出しで返す」性能要件を保つため、カスタム配置の読み出しだけに専用の往復（`GET /settings`）を増やさない判断による（今日の一言・直近4週間カレンダーと同様、読み書きが非対称な前例がある）。

目標カードは、道のりマップの縮小版（開発Todo「道のりマップ」v1.0、仕様書6.1.5）用に`roadmap_progress_ratio`（進捗比率、既存のprogress_rateを再利用。WORKのみ評価期間に対する経過日数の割合）・`roadmap_is_achieved`（達成フラグ）・`roadmap_overrun_days`（完了予測との乖離、EXAMのみ算出）の3フィールドを含む。線データ・足跡・道標等の詳細な点列は持たず、詳細版（`GET /goals/{id}/roadmap`）を開いたときに別途取得する。これにより新規データ取得をダッシュボード初期表示（2秒要件）から分離する。

`on_this_day`（`OnThisDayRead | null`、開発Todo「1年前の今日」v1.0、仕様書6.1.7）は、過去の同じ日の記録を1件表示するための値。`record_date`・`goal_id`・`goal_name`・`category`・`excerpt`・`months_ago`を持つ。`on_this_day_service.build_on_this_day_entry`が、`on_this_day.enabled`・`on_this_day.show_probability`・`on_this_day.candidate_months_ago`・`on_this_day.body_preview_chars`（いずれも`app_setting`）とサーバーの論理日から都度決定的に算出し、新規テーブルへの保存は行わない。表示しない日・候補が無い日は`null`。目標に紐づかないアプリ全体の値のため`goal_cards`配列には含めない（`has_ever_reported_record`・`weekly_digests`と同じトップレベル配置）。削除済み目標の記録は、目標の完全削除時にカスケード削除（`goal_service.delete_goal`）されDBに残らないため追加の除外フィルタなしで対象外となり、アーカイブ済み・クローズ済みの目標の記録は論理フラグのみで物理データが残るため対象に含まれる。

**資格試験テンプレート**（1.1改23、実装フェーズ分割計画書Phase38）

| メソッド | パス | 概要 |
| --- | --- | --- |
| GET | /exam-templates | 資格モード作成ウィザードが提示するテンプレート一覧。`backend/app/templates/exams/`配下のJSONを都度読み込む（DBには保存しない）。構文エラー・スキーマ不一致のファイルは警告ログを出して読み飛ばす |

**目標**

| メソッド | パス | 概要 |
| --- | --- | --- |
| GET | /goals | 目標一覧 |
| POST | /goals | 目標作成（`category`を指定。既定値EXAM。試験科目・教材・書籍・案件情報はそれぞれ別エンドポイントで追加する） |
| GET | /goals/{id} | 目標詳細（categoryがEXAMなら科目・教材・配分・負荷プロファイル、READINGなら書籍、WORKなら案件情報`work_assignment`を含む） |
| PATCH | /goals/{id} | 目標更新（`category`は更新不可。リソース配分は本エンドポイントでは扱わず`PUT /goals/{id}/slot-allocations`で更新する） |
| GET | /goals/{id}/slot-allocations | 本目標のスロット別配分の取得。全有効スロットを返し、未配分のスロットは`minutes=0`、あわせて各スロットの連続時間と他目標の配分合計（＝空き時間の算出根拠）を含める |
| PUT | /goals/{id}/slot-allocations | スロット別配分の一括更新。WORK目標に対しては`VALIDATION_ERROR`で拒否する（要件定義書R-74）。いずれかのスロットで合計が連続時間を超える場合は`RESOURCE_EXCEEDED` |
| DELETE | /goals/{id} | 目標削除（DRAFT のみ許可） |
| PATCH | /goals/{id}/archive | アーカイブ（論理削除、ACTIVE以外の状態のみ許可） |
| PATCH | /goals/{id}/unarchive | アーカイブ解除（復元） |
| DELETE | /goals/{id} | 物理削除。実行中以外のすべての状態（アーカイブ済みを含む）で許可。関連データは常にカスケード削除する（1.1改32。旧 `DELETE /goals/{id}/archived` と `cascade_study_logs` は廃止） |
| POST | /goals/{id}/activate | 進行中へ遷移。EXAMでは科目・教材・リソース配分（1スロット以上へ1分以上）を要求する。READINGでは書籍登録済み、WORKでは案件情報登録済みであることのみを要求する（READINGのリソース配分は任意。要件定義書R-64） |
| POST | /goals/{id}/pause | 一時停止へ遷移 |
| POST | /goals/{id}/resume | 中断・完了・一時停止から実行中へ復帰（1.1改32）。資格は再開日から計画を再計算し、警告を戻り値 `warnings` で返す |
| POST | /goals/{id}/complete | 完了へ遷移（資格は全科目の合否登録済みが前提、読書は読了の記録、仕事は納品等の成果を伴う終了）。読了・完了レポートは自動生成せず、出力画面の生成ボタンで生成する（1.1改32・改33） |
| POST | /goals/{id}/abandon | 中断へ遷移（資格・読書は中断、仕事は中止・打ち切り）。実行中・一時停止から可能（1.1改32） |
| POST | /goals/{id}/replan | 基準値を再設定（EXAMのみ） |
| GET | /goals/{id}/baselines | リプラン履歴の取得（EXAMのみ） |
| GET | /goals/{id}/roadmap | 道のりマップの詳細版（開発Todo「道のりマップ」v1.0、`GoalRoadmapRead`）。計画線・実績線・足跡・道標・リプラン目印・予備日・完了予測との乖離を、正規化された比率（0.0〜1.0）・日付で返す。新しい値はDBに保存せず、既存テーブル（教材・書籍・案件・AIフィードバック履歴等）から都度算出する（ロジック・プロンプト編25章） |
| GET | /goals/{id}/milestones | 節目の履行履歴の全件（開発Todo「節目のお祝い」v1.0、1.1改64）。到達の新しい順。お祝い済み・未済を問わない（分析画面「節目の記録」用） |
| GET | /goals/{id}/milestones/pending-celebrations | 未お祝い（`celebrated_at`がNULL）の節目。読み取りのみで、新たな到達判定は行わない（到達判定自体は記録確定のfinalize系POSTの副作用として行う） |
| POST | /goals/{id}/milestones/{milestone_id}/celebrate | 指定した節目をお祝い済みにする（`celebrated_at`を現在時刻に更新） |

**書籍（category=READINGの場合のみ）**

| メソッド | パス | 概要 |
| --- | --- | --- |
| POST | /goals/{id}/book | 書籍の新規作成（1目標1冊、`goal_id`のUNIQUE制約で保証） |
| PATCH | /books/{id} | 書籍情報の更新（書名、著者、総ページ数、読了目標日） |

書籍の作成は試験科目・教材と同じく目標配下のネストパス（`POST /goals/{id}/book`）とする。データ構造編1.1（改4）時点では「目標作成時に同時に行う」としていたが、実装時（Phase15）に既存の科目・教材と同じ設計（新規作成は`POST /goals/{id}/...`、個別更新は独立エンドポイント）へ揃えた。

**残日数・直近記録日・連続記録日数（・ページ進捗）の取得**

独立した`GET /goals/{id}/plan`は設けない。教材の派生値（総作業量・現在周回・残量・進捗率）が`MaterialRead`に埋め込まれているのと同じ方針で、書籍の派生値は`GET /goals/{id}`および`PATCH /books/{id}`の応答（`BookRead`）に埋め込む（都度算出、保存しない。ロジック・プロンプト編21.2）。データ構造編1.1（改4）時点では別エンドポイントを想定していたが、実装時（Phase15）に教材と同じ「Readスキーマへの埋め込み」方式へ揃えた。

**総括レポート・読了レポートの生成条件（1.1改33）**：`POST /goals/{id}/retrospective` は、資格試験（EXAM）・読書（READING）の目標について、完了（`CLOSED_WITH_RESULT`）の状態でのみ生成する。それ以外（実行中・一時停止・中断）は `INVALID_STATE_TRANSITION`（409）で拒否する。完了操作による自動生成は行わず、利用者が生成ボタンを押したときのみ生成する。匿名化エクスポートでは、完了した目標に限って匿名化版を再生成する（実行中・中断の目標ではAIを呼ばない）。仕事目標は対象外（月次報告・半期評価）。

**案件（category=WORKの場合のみ）**

| メソッド | パス | 概要 |
| --- | --- | --- |
| POST | /goals/{id}/work-assignment | 案件情報の新規登録（1目標1件、`goal_id`のUNIQUE制約で保証）。`role`（評価者／被評価者、任意）を含む |
| PATCH | /goals/{id}/work-assignment | 案件情報の更新（想定業務内容等。更新は上書き、変更履歴は保持しない。要件定義書R-73）。`role`も更新可 |

案件情報の作成・更新は書籍と異なり、目標配下のネストパス（`POST /goals/{id}/work-assignment`）に更新も統一する（`work_assignment`は`id`単体では意味を持たず、常に「その目標の案件情報」として1対1で参照されるため、`books`のような独立リソースパス`/work-assignments/{id}`は設けない）。

**チームメンバー（category=WORKの場合のみ、要件定義書R-93〜R-94、2026-09-23）**

| メソッド | パス | 概要 |
| --- | --- | --- |
| POST | /goals/{id}/work-assignment/members | メンバーの新規登録。`characteristics`を非空で指定する場合は`consent_confirmed=true`が必須（`CONSENT_REQUIRED`） |
| PATCH | /work-members/{id} | メンバーの更新（同意ゲートは作成時と同じ） |
| DELETE | /work-members/{id} | メンバーの物理削除。評価レポートが1件でも存在する場合は拒否（`VALIDATION_ERROR`、`details.reason=WORK_MEMBER_HAS_REPORTS`） |
| POST | /work-members/{id}/deactivate | メンバーの無効化（ソフトデリート） |

一覧取得専用のエンドポイントは設けない。`GET /goals/{id}`が返す`WorkAssignmentRead.members`に無効化済みも含めて全件embedし、目標詳細画面・日次報告画面の双方がこれを参照することで、追加の同期処理なしに双方の画面が常に同じ内容を表示する（要件定義書R-93「同期」）。メンバーの新規作成のみ目標配下のネストパス（`work_assignment`と同じ理由）、更新・削除・無効化は独立リソースパス（`materials.py`と同型）とする。

**月次報告・半期評価（category=WORKの場合のみ）**

| メソッド | パス | 概要 |
| --- | --- | --- |
| POST | /goals/{id}/monthly-report | 月次報告ドラフトの生成（再生成を含む。既存行があれば上書き、ロジック・プロンプト編22.6参照）。クエリパラメータ`period=YYYY-MM`で対象月を指定。省略時は「提出対象年月」の既定値＝前月（今日が2026-09なら"2026-08"）。応答には報告月（`reporting_period_key`、対象月の翌月。DBには保存しない派生値）を含む |
| GET | /goals/{id}/monthly-report | 月次報告の取得。クエリパラメータ`period=YYYY-MM`で対象月を指定。省略時はPOSTと同じ既定値（前月）。応答には報告月（`reporting_period_key`、対象月の翌月。DBには保存しない派生値）を含む |
| PATCH | /goals/{id}/monthly-report | 月次報告レビュー画面での編集（`target_goal_text`・`business_summary`・`achievement_score`・`achievement_reflection`・`next_goal_text`・`report_notes`を利用者が個別に修正。`body`は直接編集させず、保存のたびにテンプレートから再組み立てする。ロジック・プロンプト編22.6）。クエリパラメータ`period=YYYY-MM`必須。対象行が存在しない場合は新規作成する（初回の手動シード。後述の「行が存在しない場合の扱い」を参照）。保存時に`edited_at`を現在時刻に更新する |
| POST | /goals/{id}/semiannual-review | 半期評価レポートの生成（再生成を含む。既存行があれば上書き）。クエリパラメータ`period=YYYY-H1\|YYYY-H2`で対象半期を指定 |
| GET | /goals/{id}/semiannual-review | 半期評価レポートの取得。クエリパラメータ`period=YYYY-H1\|YYYY-H2`で対象半期を指定 |
| PATCH | /goals/{id}/semiannual-review | 半期評価レビュー画面での編集。クエリパラメータ`period=YYYY-H1\|YYYY-H2`必須。項目・挙動は月次報告のPATCHと同様（`report_notes`は半期評価では対象外のため受け付けない） |

いずれも`goal_retrospective`（`period_type`／`period_key`で期間を区別、WORKでは1期間1行）を読み書きする。既存の`POST /goals/{id}/retrospective`（EXAM/READING専用の総括レポート・読了レポート生成エンドポイント）はWORK目標に対してはVALIDATION_ERRORで拒否する。読書がPhase15時点で暫定的に経由した拒否ガード（後にGOAL_RETROSPECTIVE_READINGの実装で解消）と似た挙動だが、仕事目標では月次・半期という別エンドポイントを新設するため、この拒否は恒久的な仕様である点が読書と異なる（`/retrospective`はクローズ時1回のレポートを前提とした設計であり、周期的に生成し続けるWORKの月次・半期報告とは呼び出しの意味が異なるため統合しない）。

**行が存在しない場合の扱い（初回利用者への配慮）**：`target_goal_text`は前期の`next_goal_text`を複製して埋めるため、前期の行が存在しない状態（案件開始直後の初回）でPOSTすると、AIが達成度を判定する対象を持たない（`achievement_score`はNULLのまま、生成される本文にも「比較対象となる前期の目標が無いため今回は評価対象外」と明記する。ロジック・プロンプト編22.6参照）。この状態で運用を続けたくない場合、利用者は`PATCH /goals/{id}/monthly-report?period={前期のperiod_key}`を**POSTで生成する前に**呼び出し、存在しない前期の行を新規作成した上で`next_goal_text`のみ手動入力できる（PATCHは対象行が無い場合、`body`等の生成専用列を空のまま行を新規作成する。この行はAI生成を経ていないため`generated_at`は作成時刻、`edited_at`も同時刻を設定し、いずれもNULLにはしない）。

**AI評価レポート（category=WORKかつrole=EVALUATORの場合のみ、要件定義書R-95〜R-96、2026-09-23）**

| メソッド | パス | 概要 |
| --- | --- | --- |
| POST | /goals/{id}/work-assignment/evaluation-reports | 評価レポートの生成。body で`member_id`・`considerations`を指定。role≠EVALUATORの場合`VALIDATION_ERROR` |
| GET | /goals/{id}/work-assignment/evaluation-reports | 生成履歴の取得（`generated_at`降順）。クエリパラメータ`member_id`で絞込可 |
| PATCH | /goals/{id}/work-assignment/evaluation-reports/{report_id} | レビュー画面での編集（`body`のみ）。保存時に`edited_at`を現在時刻に更新する |

`work_evaluation_report`（5.3）を読み書きする。月次報告・半期評価とは異なり、生成のたびに新規行を追加する（1期間1行upsertではない）ため、PATCHは既存行の更新のみを行い、行が存在しない場合の新規作成（月次報告の「初回利用者への配慮」に相当する仕組み）は設けない（生成は必ずPOST経由で行われ、PATCH単独で新規のレポートを作る運用は想定していないため）。

**試験科目**

| メソッド | パス | 概要 |
| --- | --- | --- |
| POST | /goals/{id}/subjects | 科目追加 |
| PATCH | /subjects/{id} | 科目更新 |
| DELETE | /subjects/{id} | 科目削除 |
| POST | /subjects/{id}/fix-date | 受験日を確定日に変更し計画を再算出 |

**教材**

| メソッド | パス | 概要 |
| --- | --- | --- |
| POST | /goals/{id}/materials | 教材追加 |
| PATCH | /materials/{id} | 教材更新 |
| DELETE | /materials/{id} | 教材削除（実績がある場合は拒否） |
| POST | /materials/{id}/deactivate | 教材の無効化 |
| GET | /materials/{id}/cycles | 周回ごとの進捗、速度、品質の取得 |

**負荷プロファイル**

| メソッド | パス | 概要 |
| --- | --- | --- |
| GET | /goals/{id}/load-profiles | 一覧 |
| POST | /goals/{id}/load-profiles | 追加 |
| PATCH | /load-profiles/{id} | 更新 |
| DELETE | /load-profiles/{id} | 削除 |

**リソース**

| メソッド | パス | 概要 |
| --- | --- | --- |
| GET | /resources/slots | スロット一覧 |
| POST | /resources/slots | スロット追加 |
| PATCH | /resources/slots/{id} | スロット更新 |
| DELETE | /resources/slots/{id} | スロット削除 |
| GET | /resources/allocation | 配分状況と空き容量。スロットごとに、連続時間・目標別の配分時間・未配分の残り時間・超過フラグ（NT-09）を返す |
| GET | /resources/day-type-defaults | 曜日別既定値 |
| PUT | /resources/day-type-defaults | 曜日別既定値の一括更新 |
| GET | /resources/day-boundary-hour | 1日の境界時刻の取得 |
| PUT | /resources/day-boundary-hour | 1日の境界時刻の更新（0〜11時、仕様書10章） |

**カレンダー**

| メソッド | パス | 概要 |
| --- | --- | --- |
| GET | /calendar | 期間指定で日種別と記録状態を取得 |
| PUT | /calendar/{date}/day-type | 日種別の個別指定 |
| DELETE | /calendar/{date}/day-type | 個別指定の解除 |
| POST | /calendar/holidays/import | 祝日データの取込 |

**日次記録**

| メソッド | パス | 概要 |
| --- | --- | --- |
| GET | /records/today | 論理的な本日の日付と記録状態を取得 |
| GET | /records/{date} | 指定日の記録取得 |
| POST | /records/{date}/progress | 進捗のみ登録 |
| POST | /records/{date}/chat | AI対話の実行（1往復。資格試験＝DAILY_FEEDBACK） |
| POST | /records/{date}/reading-chat | 読書のAI対話の実行（1往復。DAILY_FEEDBACK_READING。Phase16実装） |
| POST | /records/{date}/work-chat | 仕事のAI対話の実行（1往復。DAILY_FEEDBACK_WORK） |
| POST | /records/{date}/finalize | 資格試験の報告確定 |
| POST | /records/{date}/reading-finalize | 読書の報告確定（1.1（改16）） |
| POST | /records/{date}/work-finalize | 仕事の報告確定（1.1（改16）） |
| GET | /records/{date}/quota | 指定日の日次ノルマ取得 |
| GET | /records/{date}/schedule-items | 「今日の作業項目」欄（開発Todo_スケジュール・ガントチャート_v1.1 D-32・D-33、単位4、1.1（改79））。ACTIVEな目標ごとに、報告対象日が予定期間内／進行中／予定終了日を過ぎた未着手の行かを示す`default_visible`付きで作業項目を返す。完了・中止の行、作業項目が1件も対象にならない目標は応答に含めない |
| GET | /records/{date}/previous-diary | 「前回はこう書いていました」ヒント用、goal_id指定（1.1（改22）） |
| GET | /records/{date}/previous-reading-log | 同上、book_id指定（1.1（改22）） |
| GET | /records/{date}/previous-work-log | 同上、work_assignment_id指定（1.1（改22）） |
| POST | /records/{date}/comments | コメント追加 |
| PATCH | /comments/{id} | コメント更新 |
| DELETE | /comments/{id} | コメント削除 |

`GET /records/today` は、1日の境界時刻を考慮した論理的な本日を返す。クライアント側でシステム日付から判断しない。返す記録状態は3カテゴリの集約値である（5.4参照）。

`POST /records/{date}/progress`（進捗のみ登録）は、`study_log`（教材別実績）・`reading_log`（書籍別の想起記録）・`work_log`（案件別の業務記録）の配列をまとめて受け付ける。入力があったカテゴリのみ確定済みガード・状態更新の対象になるため、他カテゴリが確定済みでも影響しない。

報告確定は`/finalize`（資格試験、`study_log`＋日記）・`/reading-finalize`（読書、`reading_log`）・`/work-finalize`（仕事、`work_log`）にカテゴリごとに分離する（1.1（改16）。AI対話エンドポイントの`/chat`・`/reading-chat`・`/work-chat`分離と同じ設計方針）。従来は`/finalize`が3カテゴリの実績を一括で受け取り単一の記録状態を更新していたため、1カテゴリの確定が他カテゴリの確定状態まで変えてしまっていた。書籍・案件ごとの個別エンドポイントは設けない（`study_log`と同様、配列で複数件をまとめて受け付ける）。`study_log`/`reading_log`/`work_log`のいずれも配列が空（0件）の状態で`/finalize`系を呼ぶことを禁止していない。これを利用し、「今日は何もしていない」ボタン（1.1（改28）、記録画面改善タスク）は空配列でカテゴリを確定する（実績行を作らずカテゴリの確定状態のみREPORTEDにする）。

**「今日の作業項目」欄（開発Todo_スケジュール・ガントチャート_v1.1 第4章・D-32〜D-39、単位4、1.1（改79））**：`POST /records/{date}/finalize`・`/reading-finalize`・`/work-finalize`・`/progress`は、任意の`schedule_item_updates`（行ID・状況・実績開始日・実績終了日の配列）を受け付ける。確定API3本はその種別の目標に属する行だけを受け付け（他の目標・他の種別・終了/非ACTIVEな目標の行は`VALIDATION_ERROR`／`INVALID_STATE_TRANSITION`）、`/progress`は種別を問わず受け付ける。検証は単位2の`schedule_service.validate_item_fields`をそのまま再利用し、実績と同じトランザクションで適用する（検証に失敗した場合は実績の保存も含めて何も反映しない）。状況・実績日が変わった行だけ`schedule_item_history`へ履歴（`source=DAILY_REPORT`または`PROGRESS_ONLY`、`record_date`＝対象日）を追加し、目標ごとに`goal_schedule.revision`を1増やす。`/progress`は`study_logs`・`reading_logs`・`work_logs`のいずれかに加えて`schedule_item_updates`の有無でも「1件以上必須」を満たせるよう緩和し、`schedule_item_updates`のみの登録では`DailyRecord`を作らず、どの種別の報告状態（報告率・連続報告日数を含む）も変えない。「今日は何もしていない」ボタンによる確定でも、作業項目の変更があればあわせて送信する。

`GET /records/{date}/previous-diary`・`/previous-reading-log`・`/previous-work-log`（1.1（改22））は、記述欄の「前回はこう書いていました」ヒント表示専用の読み取りAPIである。それぞれ対象（goal_id／book_id／work_assignment_id）を必須クエリパラメータとして受け取り、対象日より前で本文のある直近1件の`record_date`・本文を返す（該当が無ければ`null`。存在確認をエラーにしない設計は、フロントの「前回の記録が無い場合は表示しない」という任意表示の性質に合わせたもの）。空文字/NULLの本文（`daily_goal_diary.diary_body`は任意入力のため空文字の行がありうる）は「前回」として提示する意味がないため対象から除く。

**ひとこと記録モード（開発Todo「ひとこと記録」v1.0）**：`/chat`・`/reading-chat`・`/work-chat`は`quick_mode`（真偽値、既定false）を受け取る。trueの場合、短文用の`AiPurpose.DAILY_FEEDBACK_BRIEF`系（5.4参照）でAI対話を行う。`/finalize`・`/reading-finalize`・`/work-finalize`は`mood`（1〜5の整数またはnull、既定null）を受け取り、`daily_record_mood`へ保存する（カテゴリごとに高々1件、5.4参照）。`GET /records/{date}`等の応答にも`exam_mood`／`reading_mood`／`work_mood`（1〜5の整数またはnull）を含める。1行メモ自体は専用フィールドを設けず、既存の`diary_learned`（資格試験）・`free_text`（読書・仕事）へそのまま保存する（新規のリクエスト/レスポンスフィールドを増やさない、CODING_RULES.md DRYの原則）。

**AI対話エンドポイントの分離について**：データ構造編1.1（改4）時点では「`POST /records/{date}/chat` を目標ごとに独立した会話として扱う（category別にAiPurposeを切り替える）」としていたが、実装時（Phase16）に既存の`/chat`（DAILY_FEEDBACK、goal_id=NULLで複数の資格試験目標を1回答に集約する設計。16.3）とは別エンドポイント `POST /records/{date}/reading-chat`（DAILY_FEEDBACK_READING）に分離した。1回のHTTP呼び出しでcategoryを跨いで多重応答させる設計は複雑さに見合わないため、「用途ごとに会話を分離する」既存方針（16.3）をエンドポイント単位でも踏襲した。仕事目標のAI対話（`POST /records/{date}/work-chat`、DAILY_FEEDBACK_WORK）も同じ設計思想で、読書と対称の別エンドポイントとして新設する。

**分析**

| メソッド | パス | 概要 |
| --- | --- | --- |
| GET | /analytics/quality | 品質指標推移（教材別、周回別、粒度指定） |
| GET | /analytics/progress | 累積完了量と計画線 |
| GET | /analytics/forecast | 完了予測と乖離 |
| GET | /analytics/speed | 実効速度推移（周回別） |
| GET | /analytics/gantt | ガントチャート用データ |
| GET | /analytics/mood | 気分の推移（ひとこと記録モード、開発Todo「ひとこと記録」v1.0 B-06）。他の分析タブと同じ`goal_id`クエリで呼び出し、内部で`goal.category`へ解決する。気分はカテゴリ単位（goal非依存）のため、同カテゴリの別目標を指定しても結果は同じになる |

**完了処理とエクスポート**

| メソッド | パス | 概要 |
| --- | --- | --- |
| POST | /subjects/{id}/result | 受験結果の登録 |
| PATCH | /results/{id} | 受験結果の更新（クローズ前のみ） |
| GET | /goals/{id}/retrospective | 総括レポート（categoryがREADINGの場合は読了レポート）の取得。categoryがWORKの場合は対象外（VALIDATION_ERROR、下記「案件（category=WORKの場合のみ）」の月次報告・半期評価エンドポイントを使用する） |
| POST | /goals/{id}/retrospective | 総括レポート（読了レポート）の生成・再生成。categoryがWORKの場合は対象外（VALIDATION_ERROR） |
| GET | /goals/{id}/knowledge-export/preview | エクスポート内容のプレビュー |
| POST | /goals/{id}/knowledge-export | ナレッジエクスポートの実行 |
| GET | /goals/{id}/knowledge-export/progress | 匿名化実行中の進捗取得（ポーリング用） |
| GET | /goals/{id}/summary-card | ふりかえりまとめ・共有カードの集計取得（`date_from`・`date_to`で期間指定。記録日数・最長連続記録日数・テーマ頻度〈EXAM/READINGのみ〉・達成した節目・道のりマップ用進捗比率。AI呼び出しなし） |
| POST | /goals/{id}/summary-card/sentence | ふりかえりまとめの一文をAIに生成させる（`date_from`・`date_to`で期間指定。利用者の明示操作時のみ呼ぶ。結果は永続化しない） |

`POST /goals/{id}/knowledge-export` のリクエストには、含める項目のリストと匿名化の有無、出力形式を指定する。匿名化時は複数回のAI呼び出し（週次要約1件ずつ＋総括レポート）を伴いブロッキングするため、`GET /goals/{id}/knowledge-export/progress` をポーリングして進捗（完了件数／合計件数）を表示する（実装フェーズ分割計画書Phase10注意点）。進捗はプロセス内メモリで保持し、DBには保存しない。読書目標（category=READING）では週次要約が存在しないため、匿名化時のAI呼び出しは読了レポートの再生成のみとなる。仕事目標（category=WORK）も週次要約を持たないため、匿名化時のAI呼び出しは対象goalに紐づく全`goal_retrospective`（period_type問わず、すなわち生成済みの月次報告・半期評価の全件）の再生成となる。

**設定・データ管理**

| メソッド | パス | 概要 |
| --- | --- | --- |
| GET | /settings | 設定一覧 |
| PUT | /settings | 設定の一括更新 |
| GET | /settings/prompts | プロンプトテンプレート一覧 |
| PUT | /settings/prompts/{purpose} | テンプレート更新 |
| POST | /settings/prompts/{purpose}/reset | テンプレートを初期値に戻す |
| POST | /desktop/autostart/sync | 保存済みの`desktop.launch_at_login`をWindowsレジストリへ今すぐ反映する（開発Todo「リマインド導線」v1.0 D6）。応答は`{launch_at_login, supported, applied}`。自動起動の値自体の保存は`PATCH /settings`（desktopグループ）で行い、本APIは反映のみを行う |

`AppSettingsRead`/`Update`は`dashboard_layout`グループ（`cards`：`DashboardLayoutCard`の配列、ダッシュボードのカスタマイズ機能、仕様書6.1.8・1.1改87）を持つ。読み出しは`GET /dashboard`の`layout_cards`（上記）と同じ値を返すが、保存は本`PATCH /settings`（`dashboard_layout.cards`）でのみ行う。
| GET | /ai/status | 認証状態とAI基盤の稼働状況 |
| POST | /ai/login | 認証の実行（非同期）。PAT指定時の`authenticated`は、ローカルのPAT形式チェックに加え、軽量なAPI呼び出し（アシスタント一覧取得）による実疎通確認の結果（S-5 5-2、ロジック・プロンプト編16.2） |
| POST | /ai/logout | トークンの破棄 |
| GET | /ai/assistants | アシスタント一覧の取得 |
| GET | /data/export | 全データのエクスポート |
| POST | /data/import | データのインポート |
| POST | /data/backup | バックアップの作成 |
| GET | /data/backups | バックアップ一覧 |
| POST | /data/backups/{id}/restore | バックアップからの復元 |

バックアップ作成時、`backup.retention_count`（既定5）を超える古いバックアップを作成日時の古い順に自動削除する（D-02）。

**システム情報・診断ログ（SC-15、Phase40で拡張）**

| メソッド | パス | 概要 |
| --- | --- | --- |
| GET | /system-info | アプリバージョン・Pythonバージョン・ビルド日時・使用ライブラリ一覧の取得 |
| GET | /system-info/logs/export | 期間（`date_from`・`date_to`、両端含む）を指定して診断ログをダウンロードする。応答は`text/plain`（JSONスキーマなし）。ローテーション世代（`michinari.log`〜`.{LOG_BACKUP_COUNT}`）を古い→新しい順に横断し、行頭タイムスタンプで期間内の行（スタックトレース等の継続行は直前の主行に従う）のみを抽出して結合する。`date_to < date_from`は`VALIDATION_ERROR`、該当ログが無い場合はエラーにせず空文字列を返す |
| POST | /client-logs | フロントエンドが捕捉した未処理エラー（描画中の例外・イベントハンドラ内の例外・未処理のPromise rejection）を診断ログへ記録する。`message`・`stack`・`component_stack`はそれぞれ4000文字まで。`message`は改行をエスケープしてから1行で記録し、偽の行を混入させるログインジェクションを防ぐ。入力値そのもの（学習記録の本文等）は送信対象に含めない設計とする |

診断ログ（`michinari.log`、%LOCALAPPDATA%\Michinari\data\logs\、1MB×4世代でローテーション）は、設定画面（SC-11）の「AI通信ログの保存」が扱う`ai_log`テーブル（AIとの通信内容、保持期間90日で自動削除）とは別物である。診断ログにはアクセスログ（method/path/status、相関ID付き）・業務エラー・フロントの未処理エラーを記録し、**利用者の入力値そのものは記録しない**（下記セキュリティ設計参照）。

各リクエストには相関ID（`X-Request-Id`ヘッダ、12桁の16進数）を発行し、同一リクエストで出力される全てのログ行（アクセスログ・業務エラー・未分類例外）へ自動的に付与する（`logging.setLogRecordFactory`によるプロセス全体への注入、ハンドラ単位の`logging.Filter`では`caplog`等の別ハンドラに乗らないため採用しない）。フロントはレスポンスの`X-Request-Id`ヘッダを`ApiError.requestId`として保持し、エラー表示の詳細欄に「エラーID」として表示する。

**単語帳（SC-22、開発Todo_単語帳_v1.0 要件A・要件B、開発Todo_単語帳_出題導線改修_v1.0）**

1目標（EXAM）＝1単語帳に統一して以降（1.1改80）、デッキの作成・表示順更新・削除・名前/説明編集はフロントエンドから呼ばれない（デッキはユーザーに見せない内部概念のため）。これらのエンドポイント自体はAPIとして維持する（後方互換・内部整合性のため）。フロントエンドが実際に呼ぶのは一覧取得（デッキID解決用）・詳細取得・`use_in_ai`のみの更新である。

| メソッド | パス | 概要 |
| --- | --- | --- |
| GET | /goals/{goal_id}/vocab-decks | 目標に紐づく単語帳一覧（表示順）。1目標1件運用後は専らデッキID解決に使う |
| POST | /goals/{goal_id}/vocab-decks | 単語帳を作成する。対象goalが資格試験（EXAM）以外なら`VOCAB_DECK_GOAL_CATEGORY`（400）。1.1改80以降はフロントエンドから呼ばれない（`goal_service.create_goal`が内部で呼ぶ） |
| PUT | /goals/{goal_id}/vocab-decks/order | 単語帳の表示順を一括更新する。1.1改80以降はフロントエンドから呼ばれない |
| GET | /vocab-decks/{deck_id} | 単語帳詳細 |
| PATCH | /vocab-decks/{deck_id} | 単語帳の`use_in_ai`を更新する（1.1改80以降、フロントエンドは名前・説明を送らない） |
| DELETE | /vocab-decks/{deck_id} | 単語帳を削除する（カード・解答履歴もCASCADEで削除）。1.1改80以降はフロントエンドから呼ばれない |
| GET | /vocab-decks/{deck_id}/cards | カード一覧。`filter`・`sort`クエリパラメータで絞り込み・並び替え |
| POST | /vocab-decks/{deck_id}/cards | カードを追加する。デッキの上限超過は`VOCAB_DECK_CARD_LIMIT_EXCEEDED`（400） |
| PATCH | /vocab-cards/{card_id} | カードの用語・意味・別名・補足を更新する |
| PATCH | /vocab-cards/{card_id}/check | カードのチェック状態を切り替える |
| DELETE | /vocab-cards/{card_id} | カードを削除する |
| POST | /vocab-decks/{deck_id}/cards/import-preview | 一括登録のプレビュー（取り込む件数・エラー行・重複件数） |
| POST | /vocab-decks/{deck_id}/cards/import | プレビューで確定した行をカードとして一括登録する |
| GET | /vocab-decks/{deck_id}/export | 単語帳をタブ区切りテキストで書き出す |
| POST | /vocab-decks/{deck_id}/quiz-sessions | 出題セッションを開始する（サーバーにセッション自体は保存しない） |
| POST | /vocab-cards/{card_id}/answer | 単語帳の問題集での解答を記録する（`vocab_answer_log`へ追加。今日の復習の解答履歴とは別） |
| POST | /vocab-decks/{deck_id}/quiz/generate | 目標詳細「単語帳」タブの「今日の復習の問題を作る」ボタン（開発Todo_単語帳_v1.0 要件B）。その単語帳の、まだ問題を持たないカードの分だけ作る（AI呼び出し） |
| POST | /goals/{goal_id}/vocab-suggestions | 日次報告の確定成功後に呼ぶ（開発Todo_単語帳_v1.0 要件D）。`record_date`を指定し、その日の日記からAIが用語候補を抜き出しPENDINGの提案一覧を返す（AI呼び出し。既に同日の提案があれば呼び出さず既存を返す） |
| GET | /goals/{goal_id}/vocab-suggestions | その日（`record_date`必須）のPENDINGの提案一覧を返す |
| POST | /goals/{goal_id}/vocab-suggestions/{suggestion_id}/accept | 提案を採用し、指定の単語帳へカードを追加してADDEDにする。他目標の提案・単語帳は404 |
| POST | /goals/{goal_id}/vocab-suggestions/{suggestion_id}/dismiss | 提案を見送り、DISMISSEDにする。他目標の提案は404 |

**スケジュール・ガントチャート（開発Todo_スケジュール・ガントチャート_v1.1 単位2、データモデル・APIのみ。画面は単位3）**

| メソッド | パス | 概要 |
| --- | --- | --- |
| GET | /goals/{goal_id}/schedule | 行・追加列・セル・固定の設定・revision・本日（サーバーの論理日）を返す。行が存在しない目標は既定値（固定は作業項目列のみ、revision=0）を返す。画面側が必要とする内部パラメータ（`schedule.max_items`・`max_custom_columns`・`gantt_day_width_min/max_rem`、単位3で追加・1.1改78）も読み取り専用で含める。未判断のAI修正案があれば`pending_revision_proposal`に埋め込む（目標ごとに最大1件、単位5） |
| PUT | /goals/{goal_id}/schedule | 一括保存。行IDを維持する差分更新（IDがあれば更新、なければ新規作成、送られてこなかった既存のものは削除）。新規列はクライアントが振った仮キー（`temp_key`）で対応付ける。`revision`が現在値と一致しなければ`SCHEDULE_REVISION_CONFLICT`（409）、他の目標に属する行・列IDを送った場合は`VALIDATION_ERROR`（400、存在しないIDと区別しない）。状況・実績日が変わった行は`source=SCHEDULE_SCREEN`で履歴（`schedule_item_history`）を追加する |
| PUT | /goals/{goal_id}/schedule/view-setting | 固定する行数・列数を即時に保存する（`revision`は変えない）。現在の行数・既定7列+追加列数を超える値は範囲内へ収める |
| POST | /goals/{goal_id}/schedule/revision-proposals | AIによるスケジュール修正案の生成（開発Todo_スケジュール・ガントチャート_v1.1 13.7、単位5）。`trigger`（AUTO／MANUAL）・`record_date`（AUTOのみ必須）を受け取る。AUTOで遅れのある行が1件も無い場合、または有効な変更・注意のいずれも無かった場合は`proposal=null`を返す（AIは呼ぶが保存する内容が無い場合を含む）。AI未接続は`AI_AUTH_REQUIRED`、プロンプトが上限を超える場合は`SCHEDULE_REVISION_PROMPT_TOO_LONG`（409） |
| POST | /goals/{goal_id}/schedule/revision-proposals/{proposal_id}/decisions | 修正案の行ごとの判断（承認／却下／確認しました）。対象の修正案が既に`PENDING`でない場合は`SCHEDULE_REVISION_PROPOSAL_NOT_PENDING`（409）。判断対象の行の`decision`が既に未判断でない、またはWARNING/CHANGEの組み合わせ違反は`VALIDATION_ERROR`（400）。承認時に変更前の値が現在のスケジュール行の値と一致しない行は、その行だけ`applied=false`・`blocked_reason="STALE_BEFORE_VALUE"`として結果に返し、他の行は処理を継続する（D-59） |

検証ルール（必須・日付整合・状況に応じた実績日の条件付き必須等）はサービス層の1か所（`schedule_service.validate_item_fields`）に集約し、本APIの一括保存と、単位4で追加する日次報告・SC-07からの更新で共通に使う。詳細は仕様書10章参照。

**AIによるスケジュール修正案の応答への反映（単位5）**：`POST /records/{date}/finalize`・`/reading-finalize`・`/work-finalize`は、応答（`DailyRecordRead`）へ`schedule_revision_candidates`（遅れのある行を1件以上持ち、同じ報告対象日にまだAUTO生成していないACTIVE目標のID一覧）を追加する。`/progress`は確定（報告済への遷移）を伴わないため対象外。`GET /dashboard`の目標カード（`GoalCardRead`）には`has_pending_schedule_revision`を追加し、未判断の修正案がある目標かを示す（1クエリで一括取得、N+1禁止）。

**Web公開機能（開発Todo_Web公開_v1.0 単位4、ベースパス`/publish`）**

ローカルから別プロセスのWebサービス（`publish_server/`）への接続・公開操作。`publish_server`自体のAPI（閲覧・回答・認証等）は別サービスであり本書の対象外（開発Todo_Web公開_v1.0.md 4章・`docs/INFRASTRUCTURE.md`が正）。

| メソッド | パス | 概要 |
| --- | --- | --- |
| GET | /publish/connection | 接続状態（`server_url`・`username`・`connected`）を返す |
| POST | /publish/connection/account | 新規アカウントを作成して接続する（D-16：1人1アカウント）。`server_url`はSSRF対策の検証（`publish_url_validation`）を通す |
| POST | /publish/connection/login | 既存アカウントでログインして接続する（再接続・別PCからの接続） |
| DELETE | /publish/connection | 切断する（ローカルの接続状態・トークンのみ消去。サーバ側のトークン失効は行わない） |
| GET | /publish/targets | 公開対象（ガント・単語帳デッキ）の一覧と、各々の公開状態・「未反映の変更あり」判定を返す |
| GET | /publish/targets/for-goal/{goal_id} | 指定した目標が公開対象を持つか（削除確認ダイアログの警告文表示に使う） |
| GET | /publish/targets/for-deck/{deck_id} | 指定した単語帳デッキが公開対象を持つか（同上、D-28） |
| POST | /publish/targets/publish | 選択した対象をまとめて公開する（アップロード＝全置換） |
| DELETE | /publish/targets/{target_type}/{local_id} | 公開停止（D-10：サーバ側データを即削除） |
| POST | /publish/sync | 現在有効な全対象を一括で再公開する（「すべて同期」。対象ごとにbest-effort、1件の失敗で他を止めない） |
| POST | /publish/import-answers | Web側の回答実績を取り込み、ローカルの解答履歴・出題間隔へ反映する（単位5） |
| GET | /publish/history | 公開停止の履行履歴（新しい順） |

**設定連携**：`PATCH /settings`の`publish_connection.server_url`からも接続先URLを単独更新できる（`username`・`connected`はここからは書き込めない）。この経路も同じSSRF検証を通る（単位6で追加、上記6.4のSTRIDE表参照）。

**その他**

| メソッド | パス | 概要 |
| --- | --- | --- |
| GET | /daily-message | 今日の一言の取得（目標ごとに配列で返す。未生成の目標があれば生成。未決事項L-04）。AI未設定時はAI呼び出しをスキップし、`is_fallback=true`・`body=""`の固定フォールバックを200で返す（DBには保存しない、S-4 4-1） |
| GET | /health | 稼働確認 |

### 6.3 エラーコード

| コード | HTTPステータス | 意味 |
| --- | --- | --- |
| VALIDATION_ERROR | 400 | 入力値の検証エラー |
| EXAM_SUBJECT_REQUIRED | 400 | 資格試験目標の開始に必要な試験科目が未登録（教材未登録と画面上で区別するため専用コードとする） |
| MATERIAL_REQUIRED | 400 | 資格試験目標の開始に必要な教材が未登録（同上。資格試験は2026-12にリソース配分を撤廃したため、配分未設定を理由とするエラーコードは存在しない） |
| RESOURCE_EXCEEDED | 400 | あるスロットへの配分時間の合計が、そのスロットの連続時間を超過（仕様書NT-04。2026-12以降、読書目標のみが対象） |
| CYCLE_CONFLICT | 400 | 予定周回数が完了済み周回を下回る |
| BOOK_ALREADY_EXISTS | 400 | 読書目標に対し2件目の書籍を登録しようとした（1目標1冊制約違反） |
| CURRENT_PAGE_EXCEEDS_TOTAL_PAGES | 400 | 想起記録の現在ページが書籍の総ページ数を超えている（進捗率が100%を超えないようにするための検証。1.1改20） |
| WORK_ASSIGNMENT_ALREADY_EXISTS | 400 | 仕事目標に対し2件目の案件情報を登録しようとした（1目標1案件制約違反） |
| CONSENT_REQUIRED | 400 | チームメンバーの特徴・性格を、本人確認済みの確認なしに保存しようとした（要件定義書R-94、2026-09-23） |
| IMMUTABLE_RECORD | 409 | 確定済み記録への更新 |
| INVALID_STATE_TRANSITION | 409 | 許可されない状態遷移 |
| EXAM_RESULTS_INCOMPLETE | 409 | 受験結果が揃っていない資格試験目標の完了要求（確認では解消しない。完了ボタンは結果が揃うまで無効化する。1.1改32。旧 CLOSE_CONFIRMATION_REQUIRED は確認要求の廃止に伴い置換） |
| DATABASE_BUSY | 503 | SQLiteの書き込みロック待ちタイムアウト（AI生成や起動時の自動処理と保存が重なった場合）。再試行で解消しうる（1.1改32） |
| BACKDATE_LIMIT_EXCEEDED | 400 | 遡及入力の期限超過 |
| VOCAB_DECK_GOAL_CATEGORY | 400 | 単語帳を資格試験以外の目標へ作成しようとした（開発Todo_単語帳_v1.0 要件A） |
| VOCAB_IMPORT_TOO_MANY_ROWS | 400 | 単語帳の一括登録が`vocab.import_max_rows`を超える行数を送った |
| VOCAB_DECK_CARD_LIMIT_EXCEEDED | 400 | 単語帳のカード数が`vocab.deck_max_cards`を超える |
| SCHEDULE_REVISION_CONFLICT | 409 | スケジュールの一括保存時に、送信された`revision`が現在値と一致しない（他の画面での同時更新、開発Todo_スケジュール・ガントチャート_v1.1 D-07） |
| SCHEDULE_REVISION_PROPOSAL_NOT_PENDING | 409 | AIによるスケジュール修正案（単位5）の判断APIで、対象の修正案が既に`PENDING`でない（判断済み・置き換え済み）。名称が似る`SCHEDULE_REVISION_CONFLICT`とは別のコード（前者は一括保存のrevision競合、本コードは修正案の判断対象） |
| SCHEDULE_REVISION_PROMPT_TOO_LONG | 409 | AIによるスケジュール修正案の生成で、固定変数（当日の記録を含む）だけでプロンプトが`ai.max_prompt_chars`を超える（24章の目標相談チャット等と同じフェイルセーフ） |
| PUBLISH_SERVER_UNREACHABLE | 502 | Web公開サーバーへ接続できない（単位4） |
| PUBLISH_AUTHENTICATION_FAILED | 401 | Web公開サーバーでのログイン失敗（ユーザー名・パスワード不一致） |
| PUBLISH_TOKEN_INVALID | 401 | 保存済みのAPIトークンが失効・無効 |
| PUBLISH_USERNAME_ALREADY_EXISTS | 400 | Web公開アカウントのユーザー名が既に使われている |
| PUBLISH_VALIDATION_ERROR | 400 | Web公開サーバー側の入力検証エラー（接続先URLのSSRF検証〈`publish_url_validation`〉を含む） |
| PUBLISH_SERVER_ERROR | 502 | Web公開サーバー側の予期しないエラー |
| PUBLISH_NOT_CONNECTED | 409 | Web公開サーバーへ未接続の状態での公開操作 |
| ORIGIN_NOT_ALLOWED | 403 | 状態変更リクエストの`Origin`ヘッダがループバックを指していない（単位6、`backend/app/middleware/origin_guard.py`） |
| NOT_FOUND | 404 | 対象が存在しない |
| AI_AUTH_REQUIRED | 401 | AI基盤の認証が必要 |
| AI_CONFIG_ERROR | 400 | AI連携の設定不備 |
| AI_TIMEOUT | 504 | AI応答のタイムアウト |
| AI_ERROR | 502 | AI基盤からのエラー応答 |
| AI_ASSISTANT_UNAVAILABLE | 502 | 設定中のアシスタントがNewtonX側で廃止・提供終了されている（HTTP 403。401〔認証切れ〕とは異なり自動再認証の対象外）。設定画面でアシスタントの選び直しを促す（2026-12-27実機確認） |
| INTERNAL_ERROR | 500 | 想定外のエラー（DomainError/RequestValidationError以外の未分類の例外もここへ集約する最終防波堤ハンドラを持つ。1.1改24） |
| DATABASE_BUSY | 503 | SQLiteの書き込みロック待ちタイムアウト（`database is locked`）。AI生成や起動時の自動処理と保存が重なった場合に返す。再試行で解消しうるため、画面は「1〜2分待ってから再試行」を案内する。ロック以外のDB例外はINTERNAL_ERRORのまま |

**`details`のreason（1.1改24、2026-09-23にWORK_MEMBER_HAS_REPORTSを追加）**: 実績・想起記録・業務記録・評価レポートが紐づく教材/書籍/案件情報/メンバーの削除拒否は、コードは`VALIDATION_ERROR`のまま増やさず、`details`に`{"reason": "..."}`を1件付与して原因を区別する（`MATERIAL_HAS_LOGS`／`BOOK_HAS_LOGS`／`WORK_ASSIGNMENT_HAS_LOGS`／`WORK_MEMBER_HAS_REPORTS`）。フロントは`ApiError.localizedMessage`（`frontend/src/api/client.ts`）がこの`reason`を優先的に文言化する（`locales/ja.json`の`errors.reasons.*`）。

同じ`reason`の仕組みを使うエラーとして、`POST /attachments`がPDFから抽出した文字数が下限（既定50字）未満の場合（画像のみのスキャンPDF等、OCR非対応のため抽出不可）に`ATTACHMENT_EXTRACTION_FAILED`を付与する（1.1改62、2026-10-26。IPA試験の過去問PDF添付で汎用VALIDATION_ERROR文言が原因不明だった問い合わせを受け、削除拒否系reasonと同じ設計で原因を画面へ伝えるようにした）。

### 6.4 セキュリティ設計（診断ログ出力・トレース強化、Phase40）

**信頼境界**：本アプリはシングルユーザーのローカル常駐デスクトップアプリであり、`127.0.0.1`のみで待受け、既存エンドポイント全てが無認証（6.1「認証: なし」）。`POST /client-logs`は「フロントエンド（同一マシン上のブラウザ）→バックエンド」という既存の信頼境界内の入力であり、リモート攻撃者からの直接到達は想定しない。

`127.0.0.1`限定での待受けは、Web公開機能の単位4レビュー（2026-11-29）までは`BIND_HOST`（`app/constants/desktop.py`）が実際には`"0.0.0.0"`（全インタフェース）になっており、この一文が実態と食い違っていた（認証が無いことと組み合わさるとLAN上の他端末から直接到達できてしまうCRITICAL、1.1（改82））。単位6で`BIND_HOST`をループバックへ修正し、同一PC上の悪意あるWebページ対策としてOrigin検証ミドルウェアを追加したことで、本節冒頭の記述が実態どおりになった（詳細は02_技術構成.md「ローカルAPIの待ち受けアドレスとOrigin検証」）。同一マシンの別ユーザーからの到達は依然防げないという既知の制約も同節に記載した。

**脅威と対策（STRIDE）**

| 脅威 | カテゴリ | 対策 | 実装箇所 |
| --- | --- | --- | --- |
| 巨大な`message`/`stack`を送りつけログファイルを肥大化させる | D（サービス妨害） | `Field(max_length=4000)`で上限を設け、超過は既存の`RequestValidationError`ハンドラで自動400 | `backend/app/schemas/client_logs.py` |
| `message`に改行を混入させ偽のログ行（別レベル・別時刻に見える行）を挿入する（ログインジェクション） | T（改ざん） | 単一行として扱う`message`は改行を`\n`表記へエスケープしてから記録。多行が前提の`stack`/`component_stack`は明示的な区切りの下に記録する | `backend/app/api/client_logs.py` |
| 検証エラーの`details`（pydanticの`errors()`が持つ`input`キー）をそのままログすると利用者の入力値が漏洩する | I（情報漏洩） | `loc`/`type`のみを抽出してログし、`input`は使わない | `backend/app/api/errors.py` |
| ログエクスポートAPIに不正な日付範囲（`date_to < date_from`）を渡す | T（改ざん） | `ValidationError`で400。範囲の上限は設けない（同一マシン内のローカルファイルで最大でも1MB×4世代のため） | `backend/app/services/system_log_export_service.py` |
| ログファイル自体に将来的に機微情報が混入する | I（情報漏洩） | 「ログには入力値を書かない」ことをコード上のコメントで明記し、レビュー時の指針とする（完全な自動検知は困難なため、コードレビュー運用で担保するAccept判断） | 全変更箇所のコメント |
| なりすまし・権限昇格 | S/E | 認可境界自体は無い（アプリ全体の設計方針、Accept判断）が、到達経路は単位6でMitigate済み：`BIND_HOST`のループバック限定＋Origin検証ミドルウェア（1.1（改82）、上記「信頼境界」参照）。同一マシンの別ユーザーからの到達は既知の制約として残る（Accept） | `backend/app/constants/desktop.py`／`backend/app/middleware/origin_guard.py` |
| Web公開機能の接続先URL（`PUBLISH_SERVER_URL`）に内部アドレスを指定させ、ローカルの実データを外部へ送信させる（SSRF、1.1（改82）） | I（情報漏洩） | 接続時・`PATCH /settings`での単独更新時の両方でSSRF検証（ループバック・プライベート等の内部アドレス拒否、ホスト名がIPリテラルでない場合はDNS解決した全アドレスで判定）をMitigate | `backend/app/services/publish_url_validation.py` |

---

