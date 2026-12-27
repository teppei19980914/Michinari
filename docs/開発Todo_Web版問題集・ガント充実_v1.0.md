# 開発Todo：Web版「問題集」機能の新設計 ＋ Web版ガントチャートの充実

本書は、`docs/開発Todo_Web公開_v1.0.md`で実装済みのWeb公開機能（v3.0.0）を土台に、①Web版「問題集」機能を絞り込み・正誤記録つきで作り直す、②Web版ガントチャートを充実させる、という2つの拡張の設計を確定するためのTodoである。**本書は設計確定フェーズの成果物であり、本書作成時点ではソースコード・マイグレーションの変更は一切行っていない。**

利用者の想定：「ローカル版で単語やシチュエーション問題を登録するだけで、Web版からその問題を自分なりにカスタマイズして学習できるようになる」。D-06（Webは閲覧・回答専用、編集機能は作らない）は維持し、「登録・編集はローカルのみ／閲覧・出題のカスタマイズと回答はWebでも可」という役割分担を崩さない。

## 0. 決定事項

### 0.1 利用者に確認し、回答を得て確定した事項（本セッション、2026-12-24）

| # | 決定 | 値 |
| --- | --- | --- |
| U1 | 問題集機能の絞り込み・パーソナライズの土台 | **ワードノート相当の新基盤を新設する。** 既存の「復習クイズ」同期基盤（EXAM限定・`quiz_question`由来）には依存しない。ワードノートタブの絞り込みキー（`ALL`/`CHECKED`/`EVER_WRONG`/`CONSECUTIVE_WRONG`/`WEAK`/`UNANSWERED`/`UNMASTERED`、`backend/app/services/vocab_service.py:915-964`）をWeb版でもそのまま使えるようにする |
| U2 | Web版での正誤記録の反映先 | **ローカル版のワードノートタブのマスタリー表示（`vocab_answer_log`ベースのCHECKED/WEAK等の判定）に反映する。** ただし復習クイズ機能側の分析（テーマ別正答率・間隔反復、`quiz_answer_log`）への統合は不要。Web側の表示自体も正誤件数等のシンプルな集計でよく、既存分析画面と同等の作り込みは不要 |
| U3 | 旧・復習クイズ同期基盤（`published_quiz_question`・`quiz_answer_record`・`PUT/GET /publish/quiz/*`）の扱い | **今回の新設計に作り直して流用する。** 2026-12-05時点で未使用のまま残っていた資産（詳細は2章参照）を、本機能向けのテーブル・APIとして再設計する。復習クイズ機能本体（`backend`の`quiz_question`/`quiz_answer_log`、goal.category=EXAM限定の間隔反復機能）自体には手を入れない |
| U4 | 本書のスコープにWeb版ガントチャートの充実を含めるか | **含める。** 6章で設計する |

### 0.2 実装上の判断（利用者確認は不要な技術的決定。根拠を併記）

| # | 決定 | 理由 |
| --- | --- | --- |
| D1 | publish_server側テーブルは`published_quiz_question`→`published_vocab_card_stat`は作らず、カード本体は既存`published_vocab_card_snapshot`（`vocab_deck_snapshot.cards_json`）をそのまま使い、回答記録専用テーブルのみ新設する | 単語帳カードの本体データ（term/meaning等）は既にVOCAB公開時に`vocab_deck_snapshot.cards_json`へ同梱されており、二重管理すると「公開済みカードと問題集用カードが食い違う」デグレ要因になる。D-03（単語帳由来のみ）の精神を引き継ぎ、問題集はVOCABスナップショットに対する「付加情報（正誤記録・絞り込み用の集計）」としてのみ新設する（CLAUDE.md①DRYの原則） |
| D2 | 新テーブル名は`published_vocab_answer_record`（`quiz_answer_record`を作り直す） | `local_card_id`（ローカル`vocab_card.id`）を直接キーにする。旧`quiz_answer_record.question_id`が`published_quiz_question`削除でSET NULLされ出所不明になっていた設計上の弱点（`publish_server/app/models/quiz_answer_record.py`のdocstring参照）を教訓に、`vocab_deck_snapshot_id`をFK（CASCADE）で直接保持し、SET NULL後の出所不明化を構造的に起こさないようにする |
| D3 | `chosen_index`は実際に選んだ選択肢のindexをそのまま保存する（D-29にあった「正解/不正解から逆算した架空値」の簡略化は廃止） | 新方式（InstantQuiz方式の継続）では問題がブラウザ側でその場生成され、回答時に実際の選択肢indexが分かるため、簡略化する理由が無くなる。将来「あなたの回答はこれでした」等の表示を追加しても正しく動く設計にする |
| D4 | 絞り込み判定（`filter_cards`と同じロジック）はpublish_server側で行う。ロジックそのものは複製し、同一の分岐をバックエンド（`backend`）とpublish_server（別プロセス・別リポジトリ構成）の双方に持つ | 開発Todo_Web公開_v1.0.md D-24と同じ理由（publish_serverは別ディレクトリ配置のため既存`backend`モジュールを直接importしない）。ロジックの二重実装自体はCLAUDE.md①DRYの原則に反するため、両者からテストで同一の判定結果になることを保証する（3章のテスト方針参照）。将来`backend`側のロジックを変更した場合はpublish_server側も追従する必要がある旨をコード冒頭のdocstringに明記する |
| D5 | 絞り込みの閾値（`vocab.weak_accuracy_percent`・`vocab.mastery_streak`）は、VOCAB公開（再公開含む）のたびにスナップショットへ同梱する | D-05（祝日データをスナップショットへ同梱した前例）と同じ理由。publish_server側に設定画面・`app_setting`相当の仕組みを新設しない。利用者が閾値を変更した場合、次回の再公開まではWeb側に反映されない（D-01のスナップショット思想と整合、既存の挙動と同じ） |
| D6 | `is_checked`（チェック機能）を`VocabCardIn`へ追加する | `CHECKED`絞り込みの判定に必須だが現行スキーマに無い（調査で判明、1章参照）。学習の進捗を示すフラグであり、D-01が禁じる「日次報告・PAT・振り返り由来」のデータではないため追加して問題ない |
| D7 | Web→ローカル同期（取込）の対象は`vocab_answer_log`のみ。ローカル→Web方向のアップロード（旧D-29相当）は本機能では実装しない | U2の決定（Web側はシンプルな集計表示でよい）と、ローカルで解いた分をWebの表示に見せる必要性が無いことから、片方向（Web→ローカル）のみに設計を単純化する。既存のD-29（復習クイズ側のアップロード）とは完全に別物であることをコード・ドキュメントの両方で明示する（2つの「解答同期」機能の混同は本書1章で確認した通り過去に実際に発生した誤解の再発になりうるため） |
| D8 | 取込先テーブルは`vocab_answer_log`そのもの。`mode`列には固定値`CHOICE_WEB_PUBLISH`相当の新規Enum値を追加する | 既存`VocabAnswerLog.mode`（`VocabQuizMode`、`FLASH_*`/`CHOICE_*`/`TYPED_*`）はローカルでの出題形式を表す列であり、「Webで解いた」という出所を区別できないと、将来の分析でWeb由来の回答だけを除外・集計したくなった場合に対応できない。新規Enum値を1つ追加するだけで対応する（既存列の再利用、CLAUDE.md①DRYの原則） |
| D9 | Web版問題集の出題形式は当面「選択式のみ」を維持する（ローカルのFLASH/TYPED形式は追加しない） | 現行のInstantQuiz（選択式）をそのまま拡張する方針のため。ローカルのTYPED（入力式）・FLASH（表裏めくり、採点基準が主観的）をWebへ持ち込むと、正誤判定の客観性（D-07「正誤判定はサーバで実施」）との整合を別途設計する必要が生じる。要件を広げすぎないため本機能のスコープ外とする（将来別Todoで検討） |

## 1. 影響範囲（フルスキャンの結果）

### 1.1 現状の問題点（調査で確認済み、2026-12-21〜24実施）

- `publish_viewer`の復習クイズ画面（`PublishQuizPage.tsx`）は2026-12-05に「InstantQuiz」方式へ変更されており、単語帳データ（`GET /view/vocab/{deckId}`）からその場で選択式問題を生成する。**絞り込みは問題数のみ、回答はサーバへ一切送信しない**（`InstantQuizSetupForm.tsx`のdocstring）
- 2026-12-05以前に実装されていた、AI事前生成問題（`published_quiz_question`）＋サーバ記録（`quiz_answer_record`）＋双方向同期（`PUT /publish/quiz/*`・`GET /publish/quiz/answers`）の一式は、**ビューアから呼ばれなくなり未使用のまま**バックエンド側に残っている（`docs/開発Todo_Web公開_v1.0.md` v1.8参照）
- ローカルの「ワードノート」タブの絞り込み判定材料（`vocab_answer_log`、`backend/app/models/vocab.py:80-92`）は**そもそもWebへ一切同期されていない**。旧同期基盤が対象にしていたのは別テーブル（`quiz_question`/`quiz_answer_log`、goal.category=EXAM限定の「復習クイズ」機能専用）であり、ワードノート自体の成績とは無関係（`backend/app/services/publish_answer_import_service.py:9-11`に明記）
- `VocabCardIn`（`publish_server/app/schemas/vocab.py`）には`is_checked`が無く、`CHECKED`絞り込みを再現する材料が無い

### 1.2 ワードノートの絞り込みロジック（再現対象、`backend/app/services/vocab_service.py`）

| 絞り込みキー | 判定方法 | 必要なデータ |
| --- | --- | --- |
| `ALL` | 全件 | - |
| `CHECKED` | `vocab_card.is_checked == True` | カードの`is_checked`フラグ（現行スキーマに無し、D-6で追加） |
| `EVER_WRONG` | 解答ログの`incorrect_count > 0` | カードごとの正誤集計 |
| `CONSECUTIVE_WRONG` | 解答ログの`consecutive_incorrect >= 1` | 同上（直近からの連続不正解数） |
| `WEAK` | `accuracy_percent < vocab.weak_accuracy_percent` | 正答率の集計＋閾値設定（D-5で同梱） |
| `UNANSWERED` | `correct_count + incorrect_count == 0` | 同上 |
| `UNMASTERED` | 直近`vocab.mastery_streak`回が全問正解のカードID集合に含まれない | 解答ログの時系列（`_mastered_from_answer_logs`、`vocab_service.py:571-583`）＋閾値設定（D-5で同梱） |

Web版では、この判定を**publish_server側に保存された`published_vocab_answer_record`から集計して再現する**（D-4）。初回公開直後（Webでまだ誰も解いていない状態）は全カードが`UNANSWERED`に該当する。

### 1.3 Web版ガントチャートの現状（`publish_viewer/src/features/gantt/`）

- `PublishGanttPage.tsx`はガント帯（`PublishGanttChart`）のみを表示する閲覧専用画面（D-06）
- ローカル版（`frontend/src/features/schedule/`）には、ガント帯に加えて表形式パネル（`ScheduleGanttPanel`系コンポーネント、2026-12-08のパネル分離で独立）・凡例・行アクションなど、Web版には無い表示要素が多数ある
- 共有ロジックパッケージ`packages/schedule-gantt-shared/`（`scheduleGanttGeometry.ts`・`useScheduleGridGeometry.ts`等）は両者で既に共用されており、D-05の前例（土日祝の色分け計算をフロント側で共用）に倣えば表形式パネルの表示コンポーネント自体も同様に共用できる可能性が高い（6章で設計）

## 2. データモデル設計

### 2.1 publish_server側（新設・作り直し）

```
# 作り直し: quiz_answer_record → published_vocab_answer_record
published_vocab_answer_record
  id                     PK
  account_id             FK(publish_account.id, CASCADE)
  vocab_deck_snapshot_id FK(vocab_deck_snapshot.id, CASCADE)   # D-2: 出所を直接保持
  local_card_id          Integer                                # ローカルvocab_card.id
  chosen_index           Integer                                # D-3: 実際に選んだ選択肢
  is_correct             Boolean
  answered_at            DateTime
  client_answer_uuid     String, unique, index                  # 重複送信対策（既存踏襲）
```

- 旧`published_quiz_question`テーブルは、問題集機能専用の事前生成問題を保持する役割を終える。本機能はVOCABスナップショットのカードからその場で問題を作る方式（現行InstantQuiz踏襲）を継続するため、**同テーブルはマイグレーションで削除する**（D-1）
- 旧`quiz_answer_record`は`published_vocab_answer_record`へリネーム・再設計（マイグレーションで作り直す。両テーブルとも実運用で使われたデータが無い＝ビューアが呼んでいない期間しかなかったことをRenderの実データで確認してから着手する、7章参照）

### 2.2 publish_server側（VocabCardIn拡張）

```
VocabCardIn に is_checked: bool を追加（D-6）
VocabDeckUploadRequest / VocabDeckDetail に以下を追加（D-5）:
  weak_accuracy_percent: int
  mastery_streak: int
```

### 2.3 backend（ローカル）側

```
VocabAnswerLog.mode（VocabQuizMode Enum）に CHOICE_WEB_PUBLISH を追加（D-8）
```

- `publish_snapshot_builder.build_vocab_snapshot`を拡張し、`is_checked`・`weak_accuracy_percent`・`mastery_streak`を同梱する
- 旧`build_quiz_snapshot`・`PUT /publish/quiz/{local_deck_id}`呼び出しは、問題集機能が事前生成問題に依存しなくなるため撤去する

## 3. API設計

### 3.1 publish_server（閲覧・回答、Cookie認証、D-21踏襲）

| メソッド・パス | 内容 |
| --- | --- |
| `GET /view/vocab/{deck_id}/cards-with-stats?filter=WEAK&card_type=ALL` | 絞り込み済みのカード一覧＋集計を返す（D-4のロジックをpublish_server側で実行）。クエリパラメータは`filter`（`VOCAB_CARD_FILTER_KEYS`と同じ7値）・`card_type`（`ALL`/`TERM`/`SITUATION`） |
| `POST /view/vocab/{deck_id}/cards/{local_card_id}/answer` | 1問分の回答を記録（CSRF必須、D-18踏襲）。body: `chosen_index`・`is_correct`・`client_answer_uuid`。応答で正誤件数を返し画面に即時反映する |

### 3.2 publish_server（ローカルからのアップロード・同期用、Bearerトークン認証、既存`/publish`系と同じ方式）

| メソッド・パス | 内容 |
| --- | --- |
| `GET /publish/vocab-answers?since_uuid_not_in=...` | 未取込のWeb回答一覧を返す（旧`GET /publish/quiz/answers`を作り直す） |

- D-7により、ローカル→Web方向のアップロードAPI（旧`PUT /publish/quiz/{deck}/answers`）は**廃止**する

### 3.3 backend（ローカル）側

- `publish_answer_import_service.py`を作り直し、`vocab_answer_log`への取込に対応する（対象を`quiz_answer_log`から変更）。`client_answer_uuid`による二重取込防止は既存方式を踏襲
- 設定画面の「Web回答を取り込む」ボタンの説明文言を、取込先がワードノートの成績であることが分かるように更新する（ゼロハードコーディング、`frontend/src/locales/ja.json`・`en.json`両方）

## 4. フロントエンド設計（publish_viewer）

- `InstantQuizSetupForm`を拡張し、ローカルの`VocabQuizSetupForm`と同じ軸（カード種別・絞り込み・問題数）を追加する。出題形式・並び順はD-9によりスコープ外（選択式・ランダム固定を維持）
- 問題集画面は`GET /view/vocab/{deck_id}/cards-with-stats`から取得したカードで引き続きその場で選択肢を生成する（`buildInstantQuiz.ts`のロジックは流用可能、入力が全カードから絞り込み済みカードに変わるだけ）
- 回答確定時に`POST .../answer`を呼び、応答の正誤件数を画面に反映する
- 新規ロケールキー（`quiz.filterLabel`・`quiz.cardTypeFilterLabel`等、D-25命名規則踏襲）で「この結果はローカル版に同期されます」という説明文言を追加し、現行の「記録されない」という暗黙の仕様をUI上でも明確にする（現状確認した通り、記録されないことをユーザーに伝える文言が無かったため）

## 5. プライバシー・セキュリティ上の留意点

- 本機能により、「どの単語をいつ正解/不正解したか」という学習履歴がpublish_server（Render + Supabase、Public repoでの`pg_dump`バックアップはGPG暗号化済み、D-37）に新たに蓄積される。対象範囲が旧設計の「単語帳由来のAI生成問題のみ」から「公開中の単語帳の全カード」に広がる点は、記録される行数の増加として設計時に認識しておく
- 回答記録API（3.1）はCSRF必須・セッションCookie必須・account_idで常にフィルタ（D-21）という既存の保護をそのまま適用し、新規の認可境界は作らない
- 絞り込みAPI（`cards-with-stats`）は回答前の問題と同様、正解番号を含めないこと（D-07の精神を維持）。カードの`meaning`/`term`自体は単語帳データとして元々閲覧可能なため、正解番号を別途隠す対象は選択肢の並び（Web側でシャッフルする、既存踏襲）のみ

## 6. Web版ガントチャートの充実（設計・要確認事項）

D-06（閲覧専用）は維持する前提で、以下を充実候補として提案する。**どれを採用するかは実装着手前に利用者確認が必要（D-10〜D-13として提起）。**

| # | 提案 | 内容 | 留意点 |
| --- | --- | --- | --- |
| D-10（要確認） | 表形式パネルの追加 | ローカル版の`ScheduleGanttPanel`系コンポーネントをWeb版にも読取専用で表示し、ガント帯だけでなく表形式でも進捗を確認できるようにする | 進捗値（日次ノルマ達成率・残量等）はCLAUDE.md「日次ノルマ・残量・現在周回の保存禁止（都度算出）」の対象だが、これはローカル版の生きたDBに対する規約。Web版は元々スナップショット方式（D-01）のため、**公開時点で算出した値をスナップショットへ同梱する**形になる。この「スナップショットへの算出値同梱」は祝日データ（D-05）と同じ前例だが、進捗値は祝日と違い公開後すぐ陳腐化しうる（翌日には値が変わる）。再公開しない限りWeb側の進捗表示は古いままになる点を利用者に明示する必要がある |
| D-11（要確認） | 今日・期限超過のハイライト強調 | 今日の列・期限を過ぎた項目の強調表示を追加する | `today`は`GET /today`から取得できるため、閲覧時点の「今日」に対する強調は陳腐化しない（D-10と異なりリアルタイム性の問題が無い） |
| D-12（要確認） | 日表示幅のズーム操作 | 閲覧用のズームスライダー等を追加し、ガント帯の密度を利用者が調整できるようにする | 表示のみの変更で済み、データ追加は不要。実装難度は低い |
| D-13（要確認） | 複数公開対象のナビゲーション改善 | 単位9（D-04改訂）で解消した「GANTT/VOCABの判別不能」問題の再発防止の延長として、一覧画面でのラベル表示・並び順をさらに改善する | 具体的な改善内容は利用者の実際の利用感（複数目標を公開した際の見え方）次第のため、要望を聞いてから設計する |

D-11・D-12はデータ追加が不要で実装規模も小さいため、着手の優先度を高くすることを推奨する。D-10はデータ鮮度の制約を利用者に理解してもらった上での採否判断が必要、D-13は具体的な困りごとの聞き取りが先に必要、とそれぞれ性質が異なる。

## 7. 移行・デグレ確認方針

- publish_server側の`published_quiz_question`・`quiz_answer_record`は、2026-12-05以降ビューアから一切呼ばれていないことをコードで確認済み（本書1.1節）。マイグレーションでテーブルを作り直す前に、**実際にデプロイ済みのRender環境で該当テーブルの行数を確認し、0件（またはテスト目的の少数データのみ）であることを確かめてから着手する**（実データが残っていた場合は利用者に扱いを確認する）
- 復習クイズ機能本体（`backend`の`quiz_question`/`quiz_answer_log`、間隔反復ロジック）・単位9で確定した公開対象の絞り込み（EXAM×ACTIVE限定、D-04改訂）には一切手を入れないことをデグレ確認の基準に含める
- 新規追加する`VocabQuizMode.CHOICE_WEB_PUBLISH`が、既存のワードノート画面（カード一覧・出題セッション）の`mode`絞り込み・表示分岐に悪影響を与えないこと（新しいEnum値を網羅していないswitch文が無いか）を確認する
- 既存の`publish_viewer`の単体テスト（`PublishQuizPage.test.tsx`・`buildInstantQuiz.test.ts`等）は、絞り込みパラメータ追加に伴い全面的に更新が必要になる見込み

## 8. 実装単位分割案（詳細は着手時に確定）

1. 単位A：データモデル（publish_server新テーブル・`VocabCardIn`拡張・backend `VocabQuizMode`拡張、マイグレーション）
2. 単位B：publish_server API（絞り込み集計・回答記録・Web→ローカル同期用取得API）
3. 単位C：backend（スナップショット同梱拡張・取込サービスの作り直し・旧アップロードAPI廃止）
4. 単位D：publish_viewer（絞り込みUI・回答送信・文言追加）
5. 単位E：ガントチャート充実（6章でD-10〜D-13が確定した範囲のみ）
6. 単位F：横断の最終確認・ドキュメント更新（README/OPERATIONS/REQUIREMENTS/SPECIFICATION/DESIGN/CODING_RULES、必要に応じてバージョン更新）

各単位着手前に、変更範囲に応じた観点別レビュー（auth/injection/xss/secret/dependency-reviewer、CLAUDE.md「コミット前チェック」）を実施する。

## 9. 実装結果（2026-12-27）

**状況**：単位A〜Fをすべて実装完了。D-10〜D-13の採否は利用者に確認し、「すべてこのセッションで対応する」との回答を得たため、単位Eは4件（D-10表形式パネル・D-11遅れの印・D-12ズーム・D-13一覧のナビゲーション改善）すべてを対象とした。

**単位A（データモデル）**：`VocabQuizMode.CHOICE_WEB_PUBLISH`追加、`VocabAnswerLog.client_answer_uuid`追加（マイグレーション、既存行保持を検証するテスト付き）。

**単位B（publish_server API）**：`published_quiz_question`・`quiz_answer_record`を削除し`published_vocab_answer_record`を新設（D-2）。`VocabCardIn.is_checked`・`VocabDeckUploadRequest.weak_accuracy_percent`/`mastery_streak`を追加（D-5・D-6）。`vocab_card_filter_service.py`に`backend/app/services/vocab_service.py`の絞り込みロジック（`filter_cards`等）を複製（D-4）。新API：`GET /view/vocab/{deckId}/cards-with-stats`・`POST /view/vocab/{deckId}/cards/{localCardId}/answer`・`GET /publish/vocab-answers`。204テスト・100%カバレッジ（line・branch とも）。

**単位C（backend）**：`publish_snapshot_builder.build_vocab_snapshot`に`is_checked`・絞り込み閾値を同梱。`publish_answer_import_service.py`を作り直し`publish_vocab_answer_import_service.py`へ（取込先を`quiz_answer_log`から`vocab_answer_log`へ変更、D-7・D-8）。旧`upload_quiz`・双方向同期APIは廃止（D-7）。backend全体3065テスト・100%カバレッジ。

**単位D（publish_viewer）**：`InstantQuizSetupForm`にカード種別・絞り込みの選択を追加（`useInstantQuizSession`フックへ状態管理を分離）。回答確定時に`POST .../answer`を呼び、応答の正誤件数をその場のカードへ反映。「この結果はローカル版に同期されます」の案内文を追加（`quiz.syncNotice`）。publish_viewer全体96テスト・100%カバレッジ・`oxlint`/`tsc --noEmit`/本番ビルドいずれも合格。

**単位E（ガントチャート充実）**：
- D-11：`frontend/src/features/schedule/scheduleDelay.ts`の遅れ判定ロジックを`packages/schedule-gantt-shared/src/scheduleDelay.ts`へ移動・共通化（元ファイルは再エクスポートのシムに変更、`dateRange.ts`と同じ前例）。`PublishGanttRow.tsx`に遅れの印（title属性で簡易表示）・凡例を追加
- D-12：`GanttZoomControl.tsx`を新設し、1日あたりの幅の下限・上限に倍率（0.5〜2倍）を掛けるズームスライダーを追加（表示のみの変更）
- D-10：新規`PublishGanttTable.tsx`（作業項目・状況・予定/実績日の読取専用表）を追加し、「表でも確認する」チェックボックスで表示・非表示を切り替え可能にした。ローカル版の編集用`ScheduleGrid`系コンポーネントは移植せず、進捗値（日次ノルマ達成率等）も含めない設計とした
- D-13：公開物一覧（`PublishListPage.tsx`）の各行に更新日（・単語帳はカード件数も）を添え、同名の公開対象を判別しやすくした

**単位F（横断確認・ドキュメント更新）**：`frontend`の設定画面ヘルプ本文（`help.sections.publish` p1・p4〜p6）を、取込先がワードノートの成績であることが分かるように更新し、`backend/scripts/export_help_content.py`で`help_content.json`を再生成。`仕様書_ミチナリ_v1.1.md`に改85を追加し、6.22（SC-24）の6.22.3・6.22.5を更新。frontend全体2213テスト・schedule-gantt-shared全体43テストいずれも100%カバレッジで合格（`scheduleDelay.ts`移動に伴う回帰なしを確認済み）。

**未実施・要対応**：7章に記載した「実際にデプロイ済みのRender環境で`published_quiz_question`・`quiz_answer_record`の行数が0件であることを確認してから着手する」という前提条件は、本セッションでは**未確認のまま**マイグレーションを作成・ローカル検証した。本番（Render）への反映前に、利用者自身でテーブルの行数を確認すること（0件でなければ扱いを要相談）。

**コミット前チェック（レビューSubagent、2026-12-27）**：`dry-reviewer`・`style-reviewer`・`label-checker`・`auth-reviewer`・`injection-reviewer`・`xss-reviewer`・`secret-reviewer`を並列実行（依存パッケージの変更が無いため`dependency-reviewer`は対象外）。injection・XSS・secretの3件は指摘なし。残り4件はいずれもMedium/Low止まりで、全て本セッション内で対応済み：
- `label-checker`：`PublishListPage.tsx`の区切り文字`' ・ '`が未外部化 → `list.separator`ロケールキーへ外部化
- `style-reviewer`：`vocab_card_filter_service.py`のモジュール関数`mastered_card_ids`が同名引数とシャドウし、backend側の`compute_`接頭辞規約から逸脱 → `compute_mastered_card_ids`へ改名
- `dry-reviewer`：`PublishGanttRow.tsx`と`ScheduleGanttRow.tsx`で遅れの印の位置計算式が逐語的に重複 → `schedule-gantt-shared`へ`computeDelayMarkLeftRem`として切り出し、両ファイルから再利用
- `auth-reviewer`：Web回答取込（単位C）が`local_card_id`のみでローカルの`vocab_card`を特定しており、カードID再利用や複数ローカルインストール運用で別デッキ（別目標）のカードへ誤って成績が取り込まれうる（アカウント境界は越えない、同一アカウント内のデータ誤帰属） → `GET /publish/vocab-answers`のレスポンス（`VocabAnswerOut`）に`published_vocab_deck`をJOINした`local_deck_id`を追加し、ローカル側`import_remote_answers`が`vocab_card.deck_id`との一致を確認してから取り込むよう変更（不一致はスキップ）。設計書 ロジック・プロンプト編32.2・32.3（改83）へも反映済み

**修正後の全テスト回帰（2026-12-27）**：上記4件の修正後、backend全体を独立に2回フル実行し、両方とも3066 passed・100%カバレッジを確認。この過程で、修正自体に起因する回帰3件を発見し、その場で修正済み：
- `test_api_publish.py::test_import_answers_endpoint_returns_counts`・`test_publish_local_service.py::test_import_remote_answers_delegates_and_returns_result`：`local_deck_id`追加に伴い、これら2テストのモック辞書が追従していなかった（横展開漏れ）→ 修正
- `test_help_assistant_service.py::test_ask_uses_selected_sections_when_full_help_exceeds_budget`：単位F（2026-12-27早い時間帯）でpublishヘルプセクションの本文を増量した結果、同セクションのサイズと「目標」との一致数がanalyticsセクションを上回るようになり、固定の予算値（2500文字）ではpublishセクションだけが選ばれてしまっていた → テストの予算値を、実データサイズの軽微な変動では崩れない余裕を持たせた値（1420文字）に変更
その後、publish_server（204 passed・100%）・publish_viewer（96 passed・100%）・frontend（100%カバレッジ）・schedule-gantt-shared（45 passed・100%）も再実行し、いずれも緑を確認。`ruff check`（backend・publish_server）・`oxlint`・`tsc --noEmit`（publish_viewer・frontend・schedule-gantt-shared）もすべて合格。`vuln-scan.sh`（OSV）を複数回実行し、CRITICAL/HIGHは0件（Medium 1件＝pillow、ImageMath未使用のため実害なしと判断済み、`pillow_imagemath_unfixed_vuln_accepted`参照）であることを確認。
