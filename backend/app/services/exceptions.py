"""サービス層のドメイン例外。

CLAUDE.md「サービス層でのHTTP例外の送出」禁止に従い、HTTPExceptionではなくここに定義する
ドメイン例外を送出する。HTTPステータスへの変換はAPI層（Phase3以降）で行う。
"""


class DomainError(Exception):
    """サービス層が送出する例外の基底クラス。"""


class AppSettingNotFoundError(DomainError):
    """参照した app_setting.key が存在しない場合（初期投入漏れ・キー誤りを示す）。"""

    def __init__(self, key: str) -> None:
        self.key = key
        super().__init__(f"app_setting has no key='{key}'")


class PlannedCyclesBelowCompletedError(DomainError):
    """予定周回数を、既に完了した周回数未満へ変更しようとした場合（ロジック・プロンプト編 6.4）。"""

    def __init__(self, current_cycle: int, new_planned_cycles: int) -> None:
        self.current_cycle = current_cycle
        self.new_planned_cycles = new_planned_cycles
        super().__init__(
            f"Planned cycles ({new_planned_cycles}) cannot be less than "
            f"the current cycle ({current_cycle})"
        )


class NotFoundError(DomainError):
    """指定されたIDのエンティティが存在しない場合（API層でNOT_FOUNDへ変換、データ構造編6.3）。"""

    def __init__(self, entity_name: str, entity_id: object) -> None:
        self.entity_name = entity_name
        self.entity_id = entity_id
        super().__init__(f"{entity_name}(id={entity_id}) not found")


class ValidationError(DomainError):
    """入力値・状態整合の検証エラー（データ構造編6.3 VALIDATION_ERROR、仕様書10章）。"""


class AttachmentExtractionFailedError(DomainError):
    """添付PDFからテキストを抽出できなかった場合（画像のみのスキャンPDF等、A4）。

    OCRは行わない設計のため起こりうる正常系の拒否だが、原因不明の汎用VALIDATION_ERROR文言
    では利用者がなぜ拒否されたか分からない（画像のみのスキャンPDFは珍しくない、2026-10-26の
    問い合わせで判明）。エラーコード自体は増やさず、原因をdetailsのreasonで伝える
    （MaterialHasStudyLogsErrorと同じ設計）。
    """

    reason = "ATTACHMENT_EXTRACTION_FAILED"

    def __init__(self) -> None:
        super().__init__(
            "Could not extract enough text from this PDF (image-only pages are not supported)"
        )


class ExamSubjectRequiredError(DomainError):
    """目標開始に必要な試験科目が1件も登録されていない場合（仕様書7.1）。

    教材未登録・リソース配分未設定と画面上で判別できるよう、VALIDATION_ERRORとは
    別のエラーコードを持つ専用例外とする。
    """

    def __init__(self) -> None:
        super().__init__("At least one exam subject must be registered")


class MaterialRequiredError(DomainError):
    """目標開始に必要な教材が1件も登録されていない場合（仕様書7.1）。

    試験科目未登録・リソース配分未設定と画面上で判別できるよう、VALIDATION_ERRORとは
    別のエラーコードを持つ専用例外とする。
    """

    def __init__(self) -> None:
        super().__init__("At least one material must be registered")


class ResourceAllocationRequiredError(DomainError):
    """資格試験目標の開始・再開時にリソース配分が未設定（どのスロットにも1分以上の配分が
    無い）の場合（仕様書7.1）。

    試験科目未登録・教材未登録と画面上で判別できるよう、VALIDATION_ERRORとは
    別のエラーコードを持つ専用例外とする。読書目標は配分が任意のため対象外（R-64）。
    """

    def __init__(self) -> None:
        super().__init__("Resource allocation must be configured")


class ResourceAllocationExceededError(DomainError):
    """あるスロットへの配分時間の合計が、そのスロットの連続時間を超える場合
    （データ構造編5.2、仕様書NT-04）。"""

    def __init__(self, slot_name: str, total_minutes: int, capacity_minutes: int) -> None:
        self.slot_name = slot_name
        self.total_minutes = total_minutes
        self.capacity_minutes = capacity_minutes
        super().__init__(
            f'Total allocation for time slot "{slot_name}" exceeds its capacity'
            f" ({total_minutes} min / {capacity_minutes} min)"
        )


class InvalidStateTransitionError(DomainError):
    """許可されない目標の状態遷移、またはクローズ済み目標への更新（仕様書7.1、6.2）。"""


class ExamResultsIncompleteError(DomainError):
    """受験結果が揃っていない資格試験目標を完了しようとした場合（開発Todo 1-3）。

    確認を取れば実行できる状態ではなく、結果の登録が前提であるため、確認要求とは別の
    エラーとする（確認要求を廃止し、完了ボタンは結果が揃うまで無効化する）。
    """

    def __init__(self) -> None:
        super().__init__("Cannot complete because exam results are incomplete")


class MaterialHasStudyLogsError(DomainError):
    """実績（study_log）が存在する教材を削除しようとした場合（データ構造編6.2）。

    エラーコード自体はVALIDATION_ERRORのまま増やさず、原因（実績が紐づくため削除不可）を
    画面表示できるよう`reason`をAPI層（app/api/errors.py）がdetailsへ転記する
    （2026-09-19、非エンジニア向けエラー表示改善）。
    """

    reason = "MATERIAL_HAS_LOGS"

    def __init__(self, material_id: int) -> None:
        self.material_id = material_id
        super().__init__(f"Material(id={material_id}) cannot be deleted because study logs exist")


class BookAlreadyExistsError(DomainError):
    """1目標1冊の制約に反して2件目の書籍を登録しようとした場合
    （データ構造編6.3 BOOK_ALREADY_EXISTS、要件定義書R-70）。"""

    def __init__(self, goal_id: int) -> None:
        self.goal_id = goal_id
        super().__init__(f"Goal(id={goal_id}) already has a book registered")


class CurrentPageExceedsTotalPagesError(DomainError):
    """現在ページが書籍の総ページ数を超える想起記録を登録しようとした場合
    （データ構造編6.3 CURRENT_PAGE_EXCEEDS_TOTAL_PAGES、仕様変更2026-09-11）。

    汎用のValidationErrorではなく専用コードとするのは、日次報告の送信がボタンのクリック
    （ネイティブのフォーム検証を経由しない）であり、入力欄のmax属性では止められないため
    である。利用者がどの値をどう直せばよいか画面上で分かるようにする必要がある。
    """

    def __init__(self, book_id: int, total_pages: int) -> None:
        self.book_id = book_id
        self.total_pages = total_pages
        super().__init__(f"Exceeds total pages ({total_pages}) of book(id={book_id})")


class WorkAssignmentAlreadyExistsError(DomainError):
    """1目標1案件の制約に反して2件目の案件情報を登録しようとした場合
    （データ構造編6.3 WORK_ASSIGNMENT_ALREADY_EXISTS、要件定義書R-72）。"""

    def __init__(self, goal_id: int) -> None:
        self.goal_id = goal_id
        super().__init__(f"Goal(id={goal_id}) already has a work assignment registered")


class ImmutableRecordError(DomainError):
    """確定済み(REPORTED)の日次記録カテゴリを更新しようとした場合（データ構造編6.3
    IMMUTABLE_RECORD）。確定状態はカテゴリ（EXAM/READING/WORK）ごとに独立しているため、
    どのカテゴリで発生したかをメッセージに含める（仕様変更2026-09-05）。
    """

    def __init__(self, record_date: object, category: object) -> None:
        self.record_date = record_date
        self.category = category
        super().__init__(
            f"Record for {category} on {record_date} is already finalized and cannot be updated"
        )


class ConsentRequiredError(DomainError):
    """本人確認済みの確認を経ずにチームメンバーの特性・性格を保存しようとした場合
    （要件定義書6.11、第三者の機微情報を扱う初のフィールドに対する同意ゲート）。"""

    def __init__(self) -> None:
        super().__init__("Consent confirmation is required before saving traits/personality")


class WorkMemberHasEvaluationReportsError(DomainError):
    """評価レポートが存在するチームメンバーを削除しようとした場合
    （MaterialHasStudyLogsErrorのメンバー版、要件定義書6.11）。reasonの用途は同クラス参照。"""

    reason = "WORK_MEMBER_HAS_REPORTS"

    def __init__(self, member_id: int) -> None:
        self.member_id = member_id
        super().__init__(
            f"Member(id={member_id}) cannot be deleted because evaluation reports exist"
        )


class BackdateLimitExceededError(DomainError):
    """報告確定の遡及入力可能期限（当日または前日）を超えた場合
    （データ構造編6.3 BACKDATE_LIMIT_EXCEEDED、仕様書7.2）。"""

    def __init__(self, record_date: object, today: object) -> None:
        self.record_date = record_date
        self.today = today
        super().__init__(
            f"Report finalization for {record_date} is only allowed up to "
            f"the previous day (today: {today})"
        )


class RecapBodyRejectedError(DomainError):
    """振り返りのテーマ本文の更新結果が、既存の本文を下回る長さだったため採用しない場合。

    既存の内容を失わないことを優先し、そのテーマの分類を取り消して次回のバッチで再処理する。
    """


class RecapPromptTooLongError(DomainError):
    """振り返りのプロンプトが上限文字数を超え、情報を切り詰める必要が生じた場合。

    切り詰めると報告の一部が分類・統合されず失われるため、送信せず中止する。
    """


class RecapThemeNameConflictError(DomainError):
    """振り返りのテーマを、同じ目標内に既にある名前へ改名・統合しようとした場合。"""


class DailyFeedbackPromptTooLongError(DomainError):
    """日次報告フィードバック（資格試験・読書・仕事）で、当日の入力（実績・日記・対話）を
    保持したまま縮退可能な過去の記録を全て使い切っても、プロンプトが上限文字数を超える場合。

    当日の入力を切り詰めると情報が失われるため、送信せず中止する
    （S04、RecapPromptTooLongErrorと同じ考え方）。
    """


class VocabDeckGoalCategoryError(DomainError):
    """単語帳は資格試験（EXAM）の目標にのみ作成できる（開発Todo_単語帳_v1.0 §0 U1）。"""

    def __init__(self, goal_id: int) -> None:
        self.goal_id = goal_id
        super().__init__(f"Goal(id={goal_id}) is not an exam goal; vocab decks require EXAM")


class ThemeQuizGoalCategoryError(DomainError):
    """資格試験以外（読書・仕事）の目標のテーマについて復習クイズを生成しようとした場合。

    今日の復習は資格試験目標に限る（仕様変更2026-12-03、`quiz_service._ELIGIBLE_CATEGORIES`）
    ため、他カテゴリで生成しても出題先が無く無駄なAI呼び出し・孤立データになる。
    """

    def __init__(self, goal_id: int) -> None:
        self.goal_id = goal_id
        super().__init__(f"Goal(id={goal_id}) is not an exam goal; theme quizzes require EXAM")


class VocabImportTooManyRowsError(DomainError):
    """単語帳の一括登録（貼り付け）で、取り込み対象の行数が`vocab.import_max_rows`を超えた場合。

    行数のまま送られてくる解析前のテキストを無制限に処理すると、巨大な入力による負荷が
    かかるため（/threat-model DoS対策）、件数で早期に拒否する。
    """

    def __init__(self, row_count: int, max_rows: int) -> None:
        self.row_count = row_count
        self.max_rows = max_rows
        super().__init__(f"Import has {row_count} rows, which exceeds the limit of {max_rows}")


class VocabDeckCardLimitExceededError(DomainError):
    """単語帳へのカード追加（単体・一括登録とも）で`vocab.deck_max_cards`を超える場合。"""

    def __init__(self, deck_id: int, max_cards: int) -> None:
        self.deck_id = deck_id
        self.max_cards = max_cards
        super().__init__(f"VocabDeck(id={deck_id}) would exceed the card limit of {max_cards}")


class ScheduleRevisionConflictError(DomainError):
    """スケジュールの一括保存時に、送信されたrevisionが現在の値と一致しない場合
    （開発Todo_スケジュール・ガントチャート_v1.1 D-07、楽観ロック）。他の画面での
    同時更新を検知する。"""

    def __init__(self, goal_id: int, expected_revision: int, actual_revision: int) -> None:
        self.goal_id = goal_id
        self.expected_revision = expected_revision
        self.actual_revision = actual_revision
        super().__init__(
            f"Goal(id={goal_id}) schedule revision mismatch "
            f"(expected={expected_revision}, actual={actual_revision})"
        )


class ScheduleRevisionProposalNotPendingError(DomainError):
    """修正案（schedule_revision_proposal）が既にRESOLVED・SUPERSEDEDになっている状態で
    判断APIを呼んだ場合（開発Todo_スケジュール・ガントチャート_v1.1 13.7、単位5）。

    ScheduleRevisionConflictError（スケジュール一括保存の楽観ロック）と同じ「他の操作で
    状態が変わっていた」という考え方の409だが、対象がschedule_item_idではなく修正案自体
    のため別クラスとする。
    """

    def __init__(self, proposal_id: int) -> None:
        self.proposal_id = proposal_id
        super().__init__(f"ScheduleRevisionProposal(id={proposal_id}) is not PENDING")


class ScheduleRevisionPromptTooLongError(DomainError):
    """スケジュール修正案のプロンプトが、縮退可能な記録を全て削っても上限文字数を超える場合
    （`RecapPromptTooLongError`・`DailyFeedbackPromptTooLongError`と同じ考え方）。

    `schedule_rows`（スケジュールの全行）・出力形式の指示は縮退させない固定変数のため、
    末尾切り詰めフォールバックに頼ると出力形式の指示が欠落しうる。そのため切り詰めずに
    中止する。
    """
