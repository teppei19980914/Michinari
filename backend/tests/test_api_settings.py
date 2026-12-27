"""アプリ設定・プロンプトテンプレートAPIのテスト（データ構造編6.2、仕様書6.11）。"""

import json
from pathlib import Path

from app.constants.enums import AiPurpose


def test_get_settings_returns_dashboard_layout_defaults(client):
    """ダッシュボードのカスタマイズ機能（1.1改87）の既定配置がGET /settingsからも読めること
    （GET /dashboardと同じapp_setting、PATCHの往復確認用）。"""
    response = client.get("/api/v1/settings")
    assert response.status_code == 200
    cards = response.json()["dashboard_layout"]["cards"]
    assert cards[0] == {"id": "todayMessage", "span": 3, "hidden": False}
    assert len(cards) == 8


def test_patch_settings_replaces_dashboard_layout_cards(client):
    """並び替え・幅変更・非表示化をまとめて1回のPATCHで反映し、GETで読み返せること。"""
    new_cards = [
        {"id": "goalCards", "span": 3, "hidden": False},
        {"id": "stats", "span": 2, "hidden": True},
    ]
    response = client.patch(
        "/api/v1/settings",
        json={"dashboard_layout": {"cards": new_cards}},
    )
    assert response.status_code == 200, response.text
    assert response.json()["dashboard_layout"]["cards"] == new_cards

    confirmed = client.get("/api/v1/settings").json()
    assert confirmed["dashboard_layout"]["cards"] == new_cards


def test_patch_settings_rejects_dashboard_layout_card_with_invalid_span(client):
    """spanが1〜3の範囲外の場合は保存せず400を返すこと（形状検証、バックエンドは
    単純なストアに徹するがshapeだけは守る。このAPIの入力検証エラーは400、
    FastAPI既定の422ではない。app/api/errors.py参照）。"""
    response = client.patch(
        "/api/v1/settings",
        json={"dashboard_layout": {"cards": [{"id": "stats", "span": 4, "hidden": False}]}},
    )
    assert response.status_code == 400


def test_patch_settings_rejects_dashboard_layout_card_with_empty_id(client):
    response = client.patch(
        "/api/v1/settings",
        json={"dashboard_layout": {"cards": [{"id": "", "span": 1, "hidden": False}]}},
    )
    assert response.status_code == 400


def test_patch_settings_with_explicit_null_cards_keeps_existing_layout(client):
    """`cards`を明示的にnullで送った場合は何も変更しないこと（`dashboard_layout`は
    truthyだが`cards`が無い経路、`_update_dashboard_layout`内の分岐の確認）。"""
    before = client.get("/api/v1/settings").json()["dashboard_layout"]["cards"]

    response = client.patch("/api/v1/settings", json={"dashboard_layout": {"cards": None}})

    assert response.status_code == 200, response.text
    assert response.json()["dashboard_layout"]["cards"] == before


def test_get_settings_returns_grouped_defaults(client):
    response = client.get("/api/v1/settings")
    assert response.status_code == 200
    body = response.json()
    assert body["ai_connection"]["folder_prefix"] == "ミチナリ"
    assert body["display"]["default_granularity"] == "WEEK"
    assert body["display"]["accent_color"] == "blue"
    assert body["display"]["font_scale"] == "standard"
    assert body["log"]["retention_days"] == 90


def test_patch_settings_updates_only_specified_group(client):
    response = client.patch(
        "/api/v1/settings",
        json={"ai_connection": {"folder_prefix": "資格試験", "timeout_seconds": 90}},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ai_connection"]["folder_prefix"] == "資格試験"
    assert body["ai_connection"]["timeout_seconds"] == 90

    confirmed = client.get("/api/v1/settings").json()
    assert confirmed["ai_connection"]["folder_prefix"] == "資格試験"


def test_get_settings_includes_reading_assistant_uids_and_recall_window(client):
    """読書用のアシスタント設定・想起注入日数が設定画面（GET/PATCH /settings）から
    変更可能であり、実環境での疎通確認済みの既定値が入っていること
    （仕様書6.11「全ての設定項目を画面上から変更可能」、8.9.1、12章S-07解消）。"""
    response = client.get("/api/v1/settings")
    assert response.status_code == 200
    body = response.json()
    assert (
        body["ai_connection"]["assistant_uid_daily_feedback_reading"]
        == "8ed280bb-3040-4ee3-9821-66bb7a4db125"
    )
    assert (
        body["ai_connection"]["assistant_uid_goal_retrospective_reading"]
        == "d18ad1c0-c7e6-4651-9ff2-4fe86af1a73b"
    )
    assert (
        body["ai_connection"]["assistant_uid_weekly_summary_reading"]
        == "849c4042-c6de-404e-a1ce-89812eaf850e"
    )


def test_patch_settings_updates_reading_assistant_uids(client):
    response = client.patch(
        "/api/v1/settings",
        json={
            "ai_connection": {
                "assistant_uid_daily_feedback_reading": "uid-daily-reading",
                "assistant_uid_goal_retrospective_reading": "uid-retrospective-reading",
                "assistant_uid_weekly_summary_reading": "uid-weekly-summary-reading",
            },
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ai_connection"]["assistant_uid_daily_feedback_reading"] == "uid-daily-reading"
    assert (
        body["ai_connection"]["assistant_uid_goal_retrospective_reading"]
        == "uid-retrospective-reading"
    )
    assert (
        body["ai_connection"]["assistant_uid_weekly_summary_reading"]
        == "uid-weekly-summary-reading"
    )


def test_get_settings_includes_quick_record_brief_assistant_uids(client):
    """ひとこと記録モード用の短文プロンプト専用アシスタント（開発Todo「ひとこと記録」
    v1.0 Q2）が設定画面から変更可能であること（仕様書6.11）。"""
    response = client.get("/api/v1/settings")
    assert response.status_code == 200
    body = response.json()
    assert (
        body["ai_connection"]["assistant_uid_daily_feedback_brief"]
        == "c9e542e1-a324-46d5-a02e-fe6bfaebf85a"
    )
    assert (
        body["ai_connection"]["assistant_uid_daily_feedback_reading_brief"]
        == "c9e542e1-a324-46d5-a02e-fe6bfaebf85a"
    )
    assert (
        body["ai_connection"]["assistant_uid_daily_feedback_work_brief"]
        == "c9e542e1-a324-46d5-a02e-fe6bfaebf85a"
    )


def test_patch_settings_updates_quick_record_brief_assistant_uids(client):
    response = client.patch(
        "/api/v1/settings",
        json={
            "ai_connection": {
                "assistant_uid_daily_feedback_brief": "uid-brief",
                "assistant_uid_daily_feedback_reading_brief": "uid-reading-brief",
                "assistant_uid_daily_feedback_work_brief": "uid-work-brief",
            },
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ai_connection"]["assistant_uid_daily_feedback_brief"] == "uid-brief"
    assert (
        body["ai_connection"]["assistant_uid_daily_feedback_reading_brief"] == "uid-reading-brief"
    )
    assert body["ai_connection"]["assistant_uid_daily_feedback_work_brief"] == "uid-work-brief"


def test_get_settings_includes_perspective_suggestion_min_records(client):
    """観点提案の追加指示（S-4 4-3）を注入する閾値が設定画面から変更可能であること
    （仕様書6.11「全ての設定項目を画面上から変更可能」）。"""
    response = client.get("/api/v1/settings")
    assert response.status_code == 200
    assert response.json()["prompt_degradation"]["perspective_suggestion_min_records"] == 3


def test_patch_settings_updates_perspective_suggestion_min_records(client):
    response = client.patch(
        "/api/v1/settings",
        json={"prompt_degradation": {"perspective_suggestion_min_records": 5}},
    )
    assert response.status_code == 200, response.text
    assert response.json()["prompt_degradation"]["perspective_suggestion_min_records"] == 5

    confirmed = client.get("/api/v1/settings").json()
    assert confirmed["prompt_degradation"]["perspective_suggestion_min_records"] == 5


def test_get_settings_includes_work_assistant_uids(client):
    """仕事用のアシスタント設定が設定画面（GET /settings）から参照可能であり、
    実環境での疎通確認済みの既定値が入っていること（L-09解消。今回のセッションで
    読書と同様に設定APIへ露出した、仕様書6.11「全ての設定項目を画面上から変更可能」）。"""
    response = client.get("/api/v1/settings")
    assert response.status_code == 200
    body = response.json()
    assert (
        body["ai_connection"]["assistant_uid_daily_feedback_work"]
        == "8ed280bb-3040-4ee3-9821-66bb7a4db125"
    )
    assert (
        body["ai_connection"]["assistant_uid_goal_retrospective_work_monthly"]
        == "d18ad1c0-c7e6-4651-9ff2-4fe86af1a73b"
    )
    assert (
        body["ai_connection"]["assistant_uid_goal_retrospective_work_semiannual"]
        == "d18ad1c0-c7e6-4651-9ff2-4fe86af1a73b"
    )
    assert (
        body["ai_connection"]["assistant_uid_weekly_summary_work"]
        == "849c4042-c6de-404e-a1ce-89812eaf850e"
    )


def test_patch_settings_updates_work_assistant_uids(client):
    response = client.patch(
        "/api/v1/settings",
        json={
            "ai_connection": {
                "assistant_uid_daily_feedback_work": "uid-daily-work",
                "assistant_uid_goal_retrospective_work_monthly": "uid-monthly-work",
                "assistant_uid_goal_retrospective_work_semiannual": "uid-semiannual-work",
                "assistant_uid_weekly_summary_work": "uid-weekly-summary-work",
            }
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ai_connection"]["assistant_uid_daily_feedback_work"] == "uid-daily-work"
    assert (
        body["ai_connection"]["assistant_uid_goal_retrospective_work_monthly"] == "uid-monthly-work"
    )
    assert (
        body["ai_connection"]["assistant_uid_goal_retrospective_work_semiannual"]
        == "uid-semiannual-work"
    )
    assert body["ai_connection"]["assistant_uid_weekly_summary_work"] == "uid-weekly-summary-work"

    confirmed = client.get("/api/v1/settings").json()
    assert confirmed["ai_connection"]["assistant_uid_daily_feedback_work"] == "uid-daily-work"


def test_get_settings_includes_evaluation_report_work_assistant_uid(client):
    """AI評価レポート用のアシスタント設定が設定画面（GET /settings）から参照可能であり、
    既定値（月次報告・半期評価と同一の疎通確認済みアシスタント）が入っていること
    （要件定義書R-96、仕様書6.11「全ての設定項目を画面上から変更可能」、2026-09-23）。"""
    response = client.get("/api/v1/settings")
    assert response.status_code == 200
    body = response.json()
    assert (
        body["ai_connection"]["assistant_uid_evaluation_report_work"]
        == "d18ad1c0-c7e6-4651-9ff2-4fe86af1a73b"
    )


def test_patch_settings_updates_evaluation_report_work_assistant_uid(client):
    response = client.patch(
        "/api/v1/settings",
        json={"ai_connection": {"assistant_uid_evaluation_report_work": "uid-evaluation-report"}},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ai_connection"]["assistant_uid_evaluation_report_work"] == "uid-evaluation-report"

    confirmed = client.get("/api/v1/settings").json()
    assert (
        confirmed["ai_connection"]["assistant_uid_evaluation_report_work"]
        == "uid-evaluation-report"
    )


def test_patch_settings_rejects_invalid_theme(client):
    response = client.patch("/api/v1/settings", json={"display": {"theme": "rainbow"}})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_patch_settings_rejects_publish_connection_server_url_pointing_to_an_internal_address(
    client,
):
    """`PATCH /settings`単独でのWeb公開サーバーURL更新も、`connect_with_new_account`等と
    同じSSRF検証を通ること（開発Todo_Web公開_v1.0 単位6、injection-reviewerレビュー
    2026-12-01、CRITICAL：単位4時点ではこの経路に検証が無く完全にバイパスできた）。"""
    response = client.patch(
        "/api/v1/settings",
        json={"publish_connection": {"server_url": "http://169.254.169.254"}},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_patch_settings_updates_accent_color_and_font_scale(client):
    response = client.patch(
        "/api/v1/settings",
        json={"display": {"accent_color": "purple", "font_scale": "large"}},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["display"]["accent_color"] == "purple"
    assert body["display"]["font_scale"] == "large"

    confirmed = client.get("/api/v1/settings").json()
    assert confirmed["display"]["accent_color"] == "purple"
    assert confirmed["display"]["font_scale"] == "large"


def test_patch_settings_rejects_invalid_accent_color(client):
    response = client.patch("/api/v1/settings", json={"display": {"accent_color": "rainbow"}})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_patch_settings_rejects_invalid_font_scale(client):
    response = client.patch("/api/v1/settings", json={"display": {"font_scale": "huge"}})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_list_prompt_templates_returns_all_purposes(client):
    response = client.get("/api/v1/prompt-templates")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == len(AiPurpose)
    assert all(item["is_customized"] is False for item in body)


def test_update_and_reset_prompt_template(client):
    updated = client.patch("/api/v1/prompt-templates/DAILY_FEEDBACK", json={"body": "カスタム文面"})
    assert updated.status_code == 200, updated.text
    assert updated.json()["body"] == "カスタム文面"
    assert updated.json()["is_customized"] is True

    reset = client.post("/api/v1/prompt-templates/DAILY_FEEDBACK/reset")
    assert reset.status_code == 200
    assert reset.json()["is_customized"] is False
    assert reset.json()["body"] != "カスタム文面"


def test_update_prompt_template_rejects_empty_body(client):
    response = client.patch("/api/v1/prompt-templates/DAILY_FEEDBACK", json={"body": ""})
    assert response.status_code == 400


def test_prompt_template_unknown_purpose_returns_404(client):
    response = client.patch("/api/v1/prompt-templates/UNKNOWN", json={"body": "x"})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


class TestDesktopSettingsApi:
    """デスクトップ常駐・記録リマインドの設定（SC-11、Phase37）。"""

    def test_get_returns_the_desktop_group(self, client):
        body = client.get("/api/v1/settings").json()

        assert body["desktop"] == {
            "open_browser_on_startup": True,
            "launch_at_login": False,
            "notification_enabled": True,
            "notification_time": "21:00",
            "reminder_onboarding_shown": False,
            "autostart_banner_dismissed": False,
        }

    def test_patch_updates_the_desktop_group(self, client):
        response = client.patch(
            "/api/v1/settings",
            json={"desktop": {"launch_at_login": True, "notification_time": "07:30"}},
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["desktop"]["launch_at_login"] is True
        assert body["desktop"]["notification_time"] == "07:30"
        # 指定していない項目は元のまま。
        assert body["desktop"]["notification_enabled"] is True

    def test_patch_rejects_a_malformed_notification_time(self, client):
        """サービス層のドメイン例外がAPI層でエラーコードへ変換されること（技術選定書7.3）。"""
        response = client.patch(
            "/api/v1/settings", json={"desktop": {"notification_time": "25:00"}}
        )

        assert response.status_code == 400, response.text
        assert response.json()["error"]["code"] == "VALIDATION_ERROR"

    def test_patch_rejects_an_empty_notification_time(self, client):
        """スキーマ側（min_length）で弾かれる場合も同じエラーコードになること。"""
        response = client.patch("/api/v1/settings", json={"desktop": {"notification_time": ""}})

        assert response.status_code == 400, response.text
        assert response.json()["error"]["code"] == "VALIDATION_ERROR"

    def test_patch_keeps_the_stored_value_when_rejected(self, client):
        client.patch("/api/v1/settings", json={"desktop": {"notification_time": "25:00"}})

        body = client.get("/api/v1/settings").json()
        assert body["desktop"]["notification_time"] == "21:00"


class TestQuickRecordSettingsApi:
    """ひとこと記録モード（開発Todo「ひとこと記録」v1.0）の設定（SC-11）。"""

    def test_get_returns_the_quick_record_group(self, client):
        body = client.get("/api/v1/settings").json()

        assert body["quick_record"] == {
            "note_max_chars": 200,
            "last_mode_exam": "NORMAL",
            "last_mode_reading": "NORMAL",
            "last_mode_work": "NORMAL",
            "voice_hint_dismissed": False,
        }

    def test_patch_updates_the_quick_record_group(self, client):
        response = client.patch(
            "/api/v1/settings",
            json={
                "quick_record": {
                    "note_max_chars": 280,
                    "last_mode_exam": "QUICK",
                    "voice_hint_dismissed": True,
                }
            },
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["quick_record"]["note_max_chars"] == 280
        assert body["quick_record"]["last_mode_exam"] == "QUICK"
        assert body["quick_record"]["voice_hint_dismissed"] is True
        # 指定していない項目は元のまま。
        assert body["quick_record"]["last_mode_reading"] == "NORMAL"

    def test_patch_updates_note_max_chars_without_touching_voice_hint(self, client):
        """`voice_hint_dismissed`を指定しない更新でも成立すること。"""
        response = client.patch("/api/v1/settings", json={"quick_record": {"note_max_chars": 150}})

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["quick_record"]["note_max_chars"] == 150
        assert body["quick_record"]["voice_hint_dismissed"] is False

    def test_patch_rejects_an_unknown_last_mode(self, client):
        """サービス層のドメイン例外がAPI層でエラーコードへ変換されること（技術選定書7.3）。"""
        response = client.patch(
            "/api/v1/settings", json={"quick_record": {"last_mode_work": "UNKNOWN"}}
        )

        assert response.status_code == 400, response.text
        assert response.json()["error"]["code"] == "VALIDATION_ERROR"

    def test_patch_keeps_the_stored_value_when_rejected(self, client):
        client.patch("/api/v1/settings", json={"quick_record": {"last_mode_work": "UNKNOWN"}})

        body = client.get("/api/v1/settings").json()
        assert body["quick_record"]["last_mode_work"] == "NORMAL"


class TestVocabMasterySettingsApi:
    """単語帳の習得の可視化（開発Todo_単語帳_v1.0 要件E E-U1・E-U2・E-U8）の設定。"""

    def test_get_returns_the_vocab_mastery_group(self, client):
        body = client.get("/api/v1/settings").json()

        assert body["vocab_mastery"] == {
            "mastery_streak": 3,
            "mastered_terms_thresholds": "10,30,50,100,200,300,500",
        }

    def test_patch_updates_the_vocab_mastery_group(self, client):
        response = client.patch(
            "/api/v1/settings",
            json={
                "vocab_mastery": {
                    "mastery_streak": 5,
                    "mastered_terms_thresholds": "20,40",
                }
            },
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["vocab_mastery"]["mastery_streak"] == 5
        assert body["vocab_mastery"]["mastered_terms_thresholds"] == "20,40"

    def test_patch_rejects_non_positive_mastery_streak(self, client):
        response = client.patch("/api/v1/settings", json={"vocab_mastery": {"mastery_streak": 0}})

        assert response.status_code == 400, response.text

    def test_patch_rejects_malformed_mastered_terms_thresholds(self, client):
        response = client.patch(
            "/api/v1/settings", json={"vocab_mastery": {"mastered_terms_thresholds": "10,abc"}}
        )

        assert response.status_code == 400, response.text


def test_every_ai_purpose_has_a_frontend_message():
    """`AiPurpose`の全メンバーに画面文言があること（test_api_records.pyの
    test_every_context_category_has_a_frontend_messageと同種の横断チェック）。
    文言が無い用途は`t()`が未解決時にキー文字列をそのまま返す仕様
    （frontend/src/locales/t.ts）のため、「settings.promptTemplate.purpose.
    DAILY_FEEDBACK_READING」のような生のキーがプロンプトテンプレート設定画面
    （PromptTemplateSection.tsx）にそのまま表示されてしまう
    （読書・仕事向け用途の追加時にja.jsonへの反映漏れが実際に発生した、2026-09-26）。
    """
    purposes = {purpose.value for purpose in AiPurpose}
    locale_path = Path(__file__).resolve().parents[2] / "frontend" / "src" / "locales" / "ja.json"
    messages = json.loads(locale_path.read_text(encoding="utf-8"))["settings"]["promptTemplate"][
        "purpose"
    ]
    missing = sorted(purposes - set(messages))
    assert missing == [], (
        f"ja.json の settings.promptTemplate.purpose.* に文言が無い用途: {missing}"
    )
    stale = sorted(set(messages) - purposes)
    assert stale == [], f"AiPurposeに存在しない用途の文言が残っている: {stale}"
