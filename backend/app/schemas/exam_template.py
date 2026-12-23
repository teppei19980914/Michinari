"""資格試験テンプレートのレスポンススキーマ（実装フェーズ分割計画書Phase38）。

テンプレートはDBに保存せず`backend/app/templates/exams/`配下のJSONファイルとして
同梱し、都度読み込む（CLAUDE.md「データベースのスキーマを変更しないこと」）。
フィールド名は`SubjectCreate`（schemas/subject.py）・`MaterialCreate`
（schemas/material.py）と揃え、ウィザードがテンプレートの値をそのままAPIへ
引き渡せるようにしている。
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.constants.enums import PassingScoreType


class ExamTemplateSubject(BaseModel):
    name: str = Field(min_length=1)
    passing_score_type: PassingScoreType = PassingScoreType.PERCENTAGE
    passing_score: float = Field(ge=0)


class ExamTemplateMaterial(BaseModel):
    """教材分量（unit_label・total_amount・planned_cycles）は廃止済み（開発Todo_資格試験
    教材分量廃止・スケジュール統合_v1.0 D-02、教材作成ウィザードからの分量入力撤廃）。"""

    name: str = Field(min_length=1)
    #: この教材が対策する科目名（ExamTemplateSubject.nameを参照する。IDはウィザード
    #: 実行時に採番されるため、テンプレート内では名前で紐付ける）。
    subject_names: list[str] = Field(min_length=1)


class ExamTemplateRead(BaseModel):
    id: str
    exam_name: str
    subjects: list[ExamTemplateSubject] = Field(min_length=1)
    materials: list[ExamTemplateMaterial] = Field(default_factory=list)
