"""prompt_template: 仕事目標の評価レポートプロンプトへ、見出しを`【】`形式に統一し、
文末をですます調に統一、見出し以外でMarkdown記法（太字・箇条書き記号）を使わない指示を
追加する（利用者依頼2026-12-29、月次報告〈fd3d00afaa54〉と同じ整理の横展開。ダウンロード
本文がMarkdown形式ではなくテキスト形式に整形されるようにする改修）。

Revision ID: 6067aa2a155c
Revises: fd3d00afaa54
Create Date: 2026-12-29 11:56:01.384015

"""

from datetime import UTC, datetime
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "6067aa2a155c"
down_revision: Union[str, Sequence[str], None] = "fd3d00afaa54"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_PURPOSE = "EVALUATION_REPORT_WORK"

# app/init/prompt_texts_work.py の定数を一字一句転記したもの（このマイグレーション作成
# 時点のスナップショット）。マイグレーションは実行時点のappコードに依存させないため、
# prompt_texts_workモジュールをインポートせずここに複製する（fd3d00afaa54等と同じ方針）。
_OLD_BODY = """あなたは、ある評価者が部下・メンバーの人事評価を行う際の
参考資料（評価レポートのドラフト）を作成するアシスタントです。

# 評価対象メンバー
{{member_summary}}

# 評価者が記録した、これまでのAIフィードバック履歴（この案件について）
{{feedback_history}}

# それ以前の経過（週次要約）
{{weekly_summaries}}

# この案件の日々の業務記録
{{work_logs}}

# 評価者が今回入力した考慮事項
{{considerations}}

---

# 「客観性」について（重要）

このレポートに求められる「客観性」とは、評価者のその場の主観的な
印象ではなく、上記の蓄積された記録（業務記録・AIフィードバック履歴・
考慮事項）に基づいて記述することを指します。これらの入力自体は
評価者が記録・入力したものであるため、評価者のバイアスを完全に
排除できることを意味するものではありません。あなたの役割は、
入力された記録から離れて独自の判断や推測を加えることなく、
記録に現れている事実と、記録から合理的に読み取れる内容とを
区別しながら整理することです。記録に無い成果や失敗を推測で
補わないでください。

---

# 出力する内容

以下の観点を含む形で、評価レポートのドラフトを記述してください。
見出しは自由に構成して構いませんが、必ず次を含めてください。

1. この期間の業務内容・関わり方の要約（記録に基づく）
2. 記録から読み取れる強み・工夫した点
3. 記録から読み取れる課題・改善が望まれる点
4. 評価者が入力した考慮事項への言及（該当する記録と合わせて）

---

# このドラフトの目的

このドラフトは、評価者が社内の人事評価に用いる前に、必ず内容を
確認・修正することを前提としています。そのまま提出・使用される
ことは想定していません。断定的な評価（合格/不合格に類する表現）は
避け、記録に基づく記述に徹してください。

# 出力形式
簡潔な文章で記述してください。
情報の欠落を避けることを最優先とし、
文章の美しさは考慮しなくて構いません。"""


_NEW_BODY = """あなたは、ある評価者が部下・メンバーの人事評価を行う際の
参考資料（評価レポートのドラフト）を作成するアシスタントです。

# 評価対象メンバー
{{member_summary}}

# 評価者が記録した、これまでのAIフィードバック履歴（この案件について）
{{feedback_history}}

# それ以前の経過（週次要約）
{{weekly_summaries}}

# この案件の日々の業務記録
{{work_logs}}

# 評価者が今回入力した考慮事項
{{considerations}}

---

# 「客観性」について（重要）

このレポートに求められる「客観性」とは、評価者のその場の主観的な
印象ではなく、上記の蓄積された記録（業務記録・AIフィードバック履歴・
考慮事項）に基づいて記述することを指します。これらの入力自体は
評価者が記録・入力したものであるため、評価者のバイアスを完全に
排除できることを意味するものではありません。あなたの役割は、
入力された記録から離れて独自の判断や推測を加えることなく、
記録に現れている事実と、記録から合理的に読み取れる内容とを
区別しながら整理することです。記録に無い成果や失敗を推測で
補わないでください。

---

# 出力する内容

以下の観点を含む形で、評価レポートのドラフトを記述してください。
見出しは自由に構成して構いませんが、`【】`で囲んだ形式としてください。
必ず次を含めてください。

1. この期間の業務内容・関わり方の要約（記録に基づく）
2. 記録から読み取れる強み・工夫した点
3. 記録から読み取れる課題・改善が望まれる点
4. 評価者が入力した考慮事項への言及（該当する記録と合わせて）

---

# このドラフトの目的

このドラフトは、評価者が社内の人事評価に用いる前に、必ず内容を
確認・修正することを前提としています。そのまま提出・使用される
ことは想定していません。断定的な評価（合格/不合格に類する表現）は
避け、記録に基づく記述に徹してください。

# 出力形式
簡潔な文章で記述してください。
情報の欠落を避けることを最優先とし、
文章の美しさは考慮しなくて構いません。
文末は「ですます調」（敬体）に統一し、だ・である調は
使わないでください。見出し（`【】`）以外の箇所では
Markdown記法（**太字**、-や・などの箇条書き記号）を使わず、
プレーンテキストで記述してください。"""


def _prompt_template_table() -> sa.Table:
    return sa.table(
        "prompt_template",
        sa.column("purpose", sa.String),
        sa.column("body", sa.Text),
        sa.column("is_customized", sa.Boolean),
        sa.column("updated_at", sa.DateTime),
    )


def upgrade() -> None:
    """Upgrade schema.

    評価レポート（17.13）の見出しを`【】`形式に統一し、文末をですます調に統一、
    見出し以外でのMarkdown記法使用を禁じる指示を追加する（月次報告・fd3d00afaa54と
    同じ横展開）。is_customized=False（利用者が未編集）の行のみを対象とする。
    """
    bind = op.get_bind()
    prompt_template = _prompt_template_table()
    now = datetime.now(UTC)
    bind.execute(
        prompt_template.update()
        .where(
            prompt_template.c.purpose == _PURPOSE,
            prompt_template.c.is_customized.is_(False),
        )
        .values(body=_NEW_BODY, updated_at=now)
    )


def downgrade() -> None:
    """Downgrade schema.

    `【】`見出し・ですます調・Markdown不使用の指示を追加する前の旧文面へ戻す。
    upgrade同様、is_customized=Falseの行のみ対象とする。
    """
    bind = op.get_bind()
    prompt_template = _prompt_template_table()
    now = datetime.now(UTC)
    bind.execute(
        prompt_template.update()
        .where(
            prompt_template.c.purpose == _PURPOSE,
            prompt_template.c.is_customized.is_(False),
        )
        .values(body=_OLD_BODY, updated_at=now)
    )
