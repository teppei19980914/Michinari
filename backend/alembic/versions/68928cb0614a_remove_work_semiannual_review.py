"""仕事目標「半期評価」タブの完全廃止に伴うデータ移行（開発Todo_半期評価タブ完全廃止_v1.0）。

半期評価レポート生成機能（GOAL_RETROSPECTIVE_WORK_SEMIANNUAL）を削除するにあたり、
以下のテーブルから当該機能に紐づく既存データを物理削除する（利用者方針2026-12-27、
「物理削除する（推奨）」を選択）。

- goal_retrospective: period_type='SEMI_ANNUAL'の行（半期評価の生成・編集結果）。
  この列はEnum(RetrospectivePeriodType, native_enum=False, validate_strings=True)で
  あり、Python側のenumからSEMI_ANNUALを除去した後に該当行が残っていると、
  goal削除時のcascade（goal.retrospectives、cascade="all, delete-orphan"）が
  当該行をロードした時点でValueErrorになるため、コード変更に先立って削除が必須。
- ai_conversation: scope='GOAL_RETROSPECTIVE_WORK_SEMIANNUAL'の行。同じ理由
  （ConversationScope、goal.ai_conversationsのcascade）で物理削除が必須。
- ai_log: purpose='GOAL_RETROSPECTIVE_WORK_SEMIANNUAL'の行（半期評価生成時のAI通信ログ）。
  goalへのFKを持たずcascadeの対象外だが、機能の完全廃止のためデータも削除する。
- prompt_template: purpose='GOAL_RETROSPECTIVE_WORK_SEMIANNUAL'の行。
- app_setting: key='ai.assistant_uid.goal_retrospective_work_semiannual'の行。

prompt_template・app_settingの行は起動時シード（init/seed_data.py）が投入した固定値の
ため、downgradeで復元できる。一方、goal_retrospective・ai_conversation・ai_logは
利用者が生成した実データであり、物理削除後は復元できない
（downgradeではテーブル自体を元に戻さない。2026-12-27の利用者方針どおり）。

Revision ID: 68928cb0614a
Revises: 9317d4ac69d3
Create Date: 2026-12-27 00:00:00.000000

"""

from datetime import UTC, datetime
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "68928cb0614a"
down_revision: Union[str, Sequence[str], None] = "9317d4ac69d3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_PURPOSE = "GOAL_RETROSPECTIVE_WORK_SEMIANNUAL"
_ASSISTANT_UID_KEY = "ai.assistant_uid.goal_retrospective_work_semiannual"
#: init/seed_data.py のINITIAL_APP_SETTINGSにあった既定値（2026-12-27時点）。
#: 月次報告（GOAL_RETROSPECTIVE_WORK_MONTHLY）と同じアシスタントを初期値としていた。
_ASSISTANT_UID_DEFAULT_VALUE = "d18ad1c0-c7e6-4651-9ff2-4fe86af1a73b"


def _goal_retrospective_table() -> sa.Table:
    return sa.table("goal_retrospective", sa.column("period_type", sa.String))


def _ai_conversation_table() -> sa.Table:
    return sa.table("ai_conversation", sa.column("scope", sa.String))


def _ai_log_table() -> sa.Table:
    return sa.table("ai_log", sa.column("purpose", sa.String))


def _prompt_template_table() -> sa.Table:
    return sa.table(
        "prompt_template",
        sa.column("purpose", sa.String),
        sa.column("body", sa.Text),
        sa.column("is_customized", sa.Boolean),
        sa.column("updated_at", sa.DateTime),
    )


def _app_setting_table() -> sa.Table:
    return sa.table(
        "app_setting",
        sa.column("key", sa.String),
        sa.column("value", sa.Text),
        sa.column("value_type", sa.String),
        sa.column("updated_at", sa.DateTime),
    )


def upgrade() -> None:
    """Upgrade schema.

    半期評価タブの完全廃止に伴い、当該機能専用のデータを全テーブルから物理削除する。
    """
    bind = op.get_bind()
    goal_retrospective = _goal_retrospective_table()
    bind.execute(
        goal_retrospective.delete().where(goal_retrospective.c.period_type == "SEMI_ANNUAL")
    )
    ai_conversation = _ai_conversation_table()
    bind.execute(ai_conversation.delete().where(ai_conversation.c.scope == _PURPOSE))
    ai_log = _ai_log_table()
    bind.execute(ai_log.delete().where(ai_log.c.purpose == _PURPOSE))
    prompt_template = _prompt_template_table()
    bind.execute(prompt_template.delete().where(prompt_template.c.purpose == _PURPOSE))
    app_setting = _app_setting_table()
    bind.execute(app_setting.delete().where(app_setting.c.key == _ASSISTANT_UID_KEY))


def downgrade() -> None:
    """Downgrade schema.

    prompt_template・app_settingの既定値のみ復元する（起動時シードと同内容）。
    goal_retrospective・ai_conversation・ai_logの実データは物理削除済みのため復元しない
    （2026-12-27の利用者方針）。
    """
    bind = op.get_bind()
    now = datetime.now(UTC)
    bind.execute(
        _app_setting_table()
        .insert()
        .values(
            key=_ASSISTANT_UID_KEY,
            value=_ASSISTANT_UID_DEFAULT_VALUE,
            value_type="STRING",
            updated_at=now,
        )
    )
    # prompt_textsの本文を直接importせず複製する（f7c3e9a1b5d6等と同じ方針、
    # マイグレーションを実行時点のappコードに依存させないため）。
    bind.execute(
        _prompt_template_table()
        .insert()
        .values(
            purpose=_PURPOSE,
            body=_GOAL_RETROSPECTIVE_WORK_SEMIANNUAL_BODY,
            is_customized=False,
            updated_at=now,
        )
    )


_GOAL_RETROSPECTIVE_WORK_SEMIANNUAL_BODY = """以下は、ある働き手がある案件に取り組んだ、
{{target_period}}の期間における日々の業務記録です。
この記録をもとに、社内の人事評価サイクルに用いる
半期評価レポートのドラフトを作成してください。

# 評価期間について
このアプリでの半期は、3月から8月まで、
および9月から翌年2月までの2区分です
（一般的な暦半期や会計年度の上期・下期とは異なります。
3月に目標設定、8月に評価を行う人事サイクルに
合わせています）。

# 案件
{{work_summary}}

# {{target_period}}の目標
{{target_goal_text}}

# それ以前の経過（週次要約）
{{weekly_summaries}}

# {{target_period}}の業務記録
{{period_logs}}

---

# このドラフトの目的

このドラフトは、働き手が社内の半期評価フォームに
転記するための下書きです。そのまま提出されることは
想定していません。

---

# 出力する節（この順序・この見出し文字列を厳守してください）

## 業務内容の要約
半期を通じた業務内容を整理し、時期による変化や
取り組みの推移が分かるようにまとめてください。
月次報告のロールアップではなく、日々の記録そのものを
根拠にしてください。

## 達成度
「{{target_period}}の目標」に対し、業務記録から読み取れる
達成度を、以下の基準で半角数字1文字のみで判定してください。
目標が「（前半期の記録が無いため、今回は目標との比較を行いません）」
の場合は、この節を半角数字ではなく「対象外」とだけ出力してください。

5: 達成度121%以上
4: 達成度101〜120%
3: 達成度85〜100%
2: 達成度60〜84%
1: 達成度0〜59%

## 達成状況の振り返り
上記の達成度をどう判断したか、根拠を記述してください。
可能な限り、業務記録に現れる定量的な情報を根拠として
引用してください。

## 次半期の目標
この半期の記録を踏まえ、次の半期に取り組むべき内容の案を
具体的に提案してください。断定的な指示ではなく、
働き手が採否を判断できる提案として記述してください。
可能な限り、件数や期限など定量的に判定できる形で
提案してください。

---

# 記述上の注意

- 記録に現れていない成果を推測で補わないでください
- 「達成度」以外の節でノルマ達成度や優劣を評価する
  書き方はせず、事実の記述に留めてください
- 社内の人事評価者が読むことを想定した、
  簡潔で具体的な文体にしてください
- 「業務内容の要約」「達成状況の振り返り」「次半期の目標」
  の各節で、複数の異なるテーマ・業務を扱う場合は、
  テーマごとに1行とし「テーマ名：内容」の形式
  （「：」で区切る）で記述してください。単一のテーマ
  のみの場合はこの形式に従う必要はありません

{{anonymize}}"""
