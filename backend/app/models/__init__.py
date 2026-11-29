"""全モデルをここでインポートし、Base.metadata と relationship の文字列解決を保証する。"""

from app.models.ai import AiConversation, AiForbiddenTerm, AiLog
from app.models.attachment import Attachment, ChatMessageAttachment, GoalConsultationLogAttachment
from app.models.base import Base
from app.models.book import Book
from app.models.goal import (
    ExamSubject,
    Goal,
    GoalConsultationLog,
    GoalStatusHistory,
    LoadProfile,
)
from app.models.material import Material, MaterialSubject, PlanBaseline
from app.models.milestone import GoalMilestoneAchievement
from app.models.publish import PublishTarget, PublishUnpublishHistory
from app.models.quiz import QuizAnswerLog, QuizQuestion
from app.models.recap import RecapEntry, RecapTheme, RecapThemeLink
from app.models.record import (
    ChatMessage,
    DailyGoalDiary,
    DailyMessage,
    DailyRecord,
    ExamResult,
    ReadingLog,
    ReadingLogSlotTime,
    RecordComment,
    StudyLog,
    StudyLogSlotTime,
    WeeklySummary,
    WorkLog,
)
from app.models.resource import GoalSlotAllocation, ResourceSlot, ResourceSlotWeekday
from app.models.retrospective import GoalRetrospective
from app.models.schedule import (
    GoalSchedule,
    ScheduleCell,
    ScheduleColumn,
    ScheduleItem,
    ScheduleItemHistory,
)
from app.models.schedule_revision import ScheduleRevisionProposal, ScheduleRevisionProposalItem
from app.models.setting import (
    AppSetting,
    CalendarDayOverride,
    DayTypeDefault,
    Holiday,
    PromptTemplate,
)
from app.models.vocab import VocabAnswerLog, VocabCard, VocabDeck
from app.models.work import WorkAssignment

__all__ = [
    "Base",
    "GoalStatusHistory",
    "AppSetting",
    "PromptTemplate",
    "Holiday",
    "DayTypeDefault",
    "CalendarDayOverride",
    "ResourceSlot",
    "ResourceSlotWeekday",
    "GoalSlotAllocation",
    "Goal",
    "ExamSubject",
    "LoadProfile",
    "GoalConsultationLog",
    "Material",
    "MaterialSubject",
    "PlanBaseline",
    "DailyRecord",
    "StudyLog",
    "StudyLogSlotTime",
    "Book",
    "ReadingLog",
    "ReadingLogSlotTime",
    "WorkAssignment",
    "WorkLog",
    "ChatMessage",
    "RecordComment",
    "DailyGoalDiary",
    "WeeklySummary",
    "RecapEntry",
    "RecapTheme",
    "RecapThemeLink",
    "DailyMessage",
    "ExamResult",
    "GoalRetrospective",
    "AiConversation",
    "AiForbiddenTerm",
    "AiLog",
    "Attachment",
    "ChatMessageAttachment",
    "GoalConsultationLogAttachment",
    "GoalMilestoneAchievement",
    "QuizQuestion",
    "QuizAnswerLog",
    "VocabDeck",
    "VocabCard",
    "VocabAnswerLog",
    "GoalSchedule",
    "ScheduleItem",
    "ScheduleColumn",
    "ScheduleCell",
    "ScheduleItemHistory",
    "ScheduleRevisionProposal",
    "ScheduleRevisionProposalItem",
    "PublishTarget",
    "PublishUnpublishHistory",
]
