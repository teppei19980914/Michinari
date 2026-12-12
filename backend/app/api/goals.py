"""目標・試験科目・負荷プロファイルのAPI（データ構造編6.2、実装フェーズ分割計画書Phase3）。

教材の新規作成は目標配下のネストパス（POST /goals/{id}/materials）であるため本ファイルに置き、
個別教材の更新・削除等は materials.py に置く（データ構造編6.2のエンドポイント一覧に準拠）。
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.books import serialize_book
from app.api.materials import serialize_material
from app.api.work import serialize_work_assignment, serialize_work_member
from app.constants.enums import PublishUnpublishReason
from app.database import get_db
from app.models.goal import ExamSubject, Goal
from app.schemas.book import BookCreate, BookRead
from app.schemas.goal import (
    GoalCreate,
    GoalDetailRead,
    GoalRead,
    GoalResumeRead,
    GoalUpdate,
    PlanBaselineRead,
)
from app.schemas.load_profile import LoadProfileCreate, LoadProfileRead, LoadProfileUpdate
from app.schemas.material import MaterialCreate, MaterialRead
from app.schemas.resource import SlotAllocationRead, SlotAllocationUpdate
from app.schemas.roadmap import (
    GoalRoadmapRead,
    RoadmapFootprintRead,
    RoadmapPointRead,
    RoadmapVocabMasteryRead,
)
from app.schemas.subject import (
    ExamResultRead,
    SubjectCreate,
    SubjectFixDateRequest,
    SubjectRead,
    SubjectUpdate,
)
from app.schemas.work import (
    WorkAssignmentCreate,
    WorkAssignmentRead,
    WorkAssignmentUpdate,
    WorkMemberCreate,
    WorkMemberRead,
)
from app.services import (
    allocation_service,
    book_service,
    goal_service,
    goal_service_lifecycle,
    goal_service_load_profile,
    material_service,
    publish_local_service,
    roadmap_service,
    subject_service,
    work_member_service,
    work_service,
)
from app.services.exceptions import NotFoundError

router = APIRouter(tags=["goals"])


def serialize_goal(goal: Goal) -> GoalRead:
    """is_achieved（都度算出、CLAUDE.md 保存禁止）を明示的に付与する
    （serialize_subjectと同じ理由で自動のfrom_attributes変換に頼らない。is_achievedは
    ORM上の属性ではないため、model_validateにそのまま渡すと検証エラーになる）。"""
    return GoalRead(
        id=goal.id,
        category=goal.category,
        name=goal.name,
        start_date=goal.start_date,
        status=goal.status,
        memo=goal.memo,
        activated_at=goal.activated_at,
        closed_at=goal.closed_at,
        archived_at=goal.archived_at,
        resumed_at=goal.resumed_at,
        available_operations=goal_service.available_operations(goal),
        is_achieved=goal_service_lifecycle.compute_is_achieved(goal),
    )


def serialize_subject(subject: ExamSubject) -> SubjectRead:
    """受験結果（1:1、任意）を明示的に付与する（materials.serialize_materialと同じ理由で
    自動のネストfrom_attributes変換に頼らない、CLAUDE.md DRYの原則で共通化）。"""
    return SubjectRead(
        id=subject.id,
        goal_id=subject.goal_id,
        name=subject.name,
        exam_date_type=subject.exam_date_type,
        exam_date_from=subject.exam_date_from,
        exam_date_to=subject.exam_date_to,
        exam_date_fixed=subject.exam_date_fixed,
        passing_score=subject.passing_score,
        passing_score_type=subject.passing_score_type,
        passing_score_max=subject.passing_score_max,
        display_order=subject.display_order,
        exam_result=ExamResultRead.model_validate(subject.exam_result)
        if subject.exam_result is not None
        else None,
    )


def _serialize_goal_detail(session: Session, goal: Goal) -> GoalDetailRead:
    return GoalDetailRead(
        **serialize_goal(goal).model_dump(),
        exam_subjects=[serialize_subject(s) for s in goal.exam_subjects],
        materials=[serialize_material(session, m) for m in goal.materials],
        load_profiles=[LoadProfileRead.model_validate(p) for p in goal.load_profiles],
        book=serialize_book(session, goal.book) if goal.book is not None else None,
        work_assignment=serialize_work_assignment(session, goal.work_assignment)
        if goal.work_assignment is not None
        else None,
    )


@router.get("/goals", response_model=list[GoalRead])
def list_goals(session: Session = Depends(get_db)) -> list[GoalRead]:
    return [serialize_goal(g) for g in goal_service.list_goals(session)]


@router.post("/goals", response_model=GoalRead, status_code=status.HTTP_201_CREATED)
def create_goal(payload: GoalCreate, session: Session = Depends(get_db)) -> GoalRead:
    goal = goal_service.create_goal(session, **payload.model_dump())
    session.commit()
    return serialize_goal(goal)


@router.get("/goals/{goal_id}", response_model=GoalDetailRead)
def get_goal(goal_id: int, session: Session = Depends(get_db)) -> GoalDetailRead:
    goal = goal_service.get_goal(session, goal_id)
    return _serialize_goal_detail(session, goal)


@router.patch("/goals/{goal_id}", response_model=GoalRead)
def update_goal(goal_id: int, payload: GoalUpdate, session: Session = Depends(get_db)) -> GoalRead:
    goal = goal_service.get_goal(session, goal_id)
    goal_service.update_goal(session, goal, **payload.model_dump(exclude_unset=True))
    session.commit()
    return serialize_goal(goal)


def _serialize_allocations(
    views: list[allocation_service.SlotAllocationView],
) -> list[SlotAllocationRead]:
    return [
        SlotAllocationRead(
            slot_id=view.slot_id,
            slot_name=view.slot_name,
            environment=view.environment,
            weekdays=view.weekdays,
            duration_minutes=view.duration_minutes,
            minutes=view.minutes,
            others_minutes=view.others_minutes,
            is_over_capacity=view.is_over_capacity,
        )
        for view in views
    ]


@router.get("/goals/{goal_id}/slot-allocations", response_model=list[SlotAllocationRead])
def list_slot_allocations(
    goal_id: int, session: Session = Depends(get_db)
) -> list[SlotAllocationRead]:
    """本目標のスロット別配分（仕様書6.2「リソース配分タブ」）。

    全ての時間枠を行として返す。未配分の枠は minutes=0 とし、空き時間の算出根拠として
    連続時間と他目標の配分合計を併せて返す。
    """
    goal = goal_service.get_goal(session, goal_id)
    return _serialize_allocations(allocation_service.list_allocations(session, goal))


@router.put("/goals/{goal_id}/slot-allocations", response_model=list[SlotAllocationRead])
def update_slot_allocations(
    goal_id: int, payload: SlotAllocationUpdate, session: Session = Depends(get_db)
) -> list[SlotAllocationRead]:
    """スロット別配分の一括更新。送信されなかった時間枠は0分として扱う。"""
    goal = goal_service.get_goal(session, goal_id)
    goal_service.ensure_goal_editable(goal)
    views = allocation_service.replace_allocations(
        session, goal, {entry.slot_id: entry.minutes for entry in payload.allocations}
    )
    session.commit()
    return _serialize_allocations(views)


@router.delete("/goals/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_goal(goal_id: int, session: Session = Depends(get_db)) -> None:
    """目標を物理削除する（実行中以外のすべて。関連データは常にカスケード削除、開発Todo 1-4）。

    Web公開中のデータがあれば連動して公開停止する（開発Todo_Web公開_v1.0 D-27）。
    物理削除は履歴を残さない仕様のため、`publish_target`がカスケード削除される前に
    対象一覧だけ取得しておく。
    """
    goal = goal_service.get_goal(session, goal_id)
    publish_targets = publish_local_service.find_enabled_targets_for_goal(session, goal_id)
    goal_service.delete_goal(session, goal)
    session.commit()
    publish_local_service.delete_remote_targets_silently(session, publish_targets)


@router.patch("/goals/{goal_id}/archive", response_model=GoalRead)
def archive_goal(goal_id: int, session: Session = Depends(get_db)) -> GoalRead:
    goal = goal_service.get_goal(session, goal_id)
    goal_service.archive_goal(session, goal)
    session.commit()
    return serialize_goal(goal)


@router.patch("/goals/{goal_id}/unarchive", response_model=GoalRead)
def unarchive_goal(goal_id: int, session: Session = Depends(get_db)) -> GoalRead:
    goal = goal_service.get_goal(session, goal_id)
    goal_service.unarchive_goal(session, goal)
    session.commit()
    return serialize_goal(goal)


@router.post("/goals/{goal_id}/activate", response_model=GoalRead)
def activate_goal(goal_id: int, session: Session = Depends(get_db)) -> GoalRead:
    goal = goal_service.get_goal(session, goal_id)
    goal_service_lifecycle.activate_goal(session, goal)
    session.commit()
    return serialize_goal(goal)


@router.post("/goals/{goal_id}/pause", response_model=GoalRead)
def pause_goal(goal_id: int, session: Session = Depends(get_db)) -> GoalRead:
    """進行中→一時停止（仕様書7.1）。

    Web公開中のデータがあれば連動して公開停止する（開発Todo_Web公開_v1.0 D-27改訂）。
    """
    goal = goal_service.get_goal(session, goal_id)
    goal_service_lifecycle.pause_goal(session, goal)
    session.commit()
    publish_local_service.unpublish_goal_targets_best_effort(
        session, goal_id, PublishUnpublishReason.GOAL_PAUSED
    )
    session.commit()
    return serialize_goal(goal)


@router.post("/goals/{goal_id}/resume", response_model=GoalResumeRead)
def resume_goal(goal_id: int, session: Session = Depends(get_db)) -> GoalResumeRead:
    """一時停止・中断・完了から再開する（開発Todo 1-5）。再計画の警告は warnings で返す。"""
    goal = goal_service.get_goal(session, goal_id)
    result = goal_service_lifecycle.resume_goal(session, goal)
    session.commit()
    return GoalResumeRead(**serialize_goal(result.goal).model_dump(), warnings=result.warnings)


@router.post("/goals/{goal_id}/complete", response_model=GoalRead)
def complete_goal(goal_id: int, session: Session = Depends(get_db)) -> GoalRead:
    """完了する（実行中→完了。読書では「読了」と表示する、開発Todo 1-3）。

    Web公開中のデータがあれば連動して公開停止する（開発Todo_Web公開_v1.0 D-27）。
    publish_serverへの到達に失敗しても完了操作自体は失敗させない
    （`publish_local_service.unpublish_goal_targets_best_effort`参照）。
    """
    goal = goal_service.get_goal(session, goal_id)
    goal_service_lifecycle.complete_goal(session, goal)
    session.commit()
    publish_local_service.unpublish_goal_targets_best_effort(
        session, goal_id, PublishUnpublishReason.GOAL_COMPLETED
    )
    session.commit()
    return serialize_goal(goal)


@router.post("/goals/{goal_id}/abandon", response_model=GoalRead)
def abandon_goal(goal_id: int, session: Session = Depends(get_db)) -> GoalRead:
    """中断する（実行中・一時停止→中断。仕事では「中止・打ち切り」と表示する、開発Todo 1-3）。

    Web公開中のデータがあれば連動して公開停止する（開発Todo_Web公開_v1.0 D-27）。
    """
    goal = goal_service.get_goal(session, goal_id)
    goal_service_lifecycle.abandon_goal(session, goal)
    session.commit()
    publish_local_service.unpublish_goal_targets_best_effort(
        session, goal_id, PublishUnpublishReason.GOAL_ABANDONED
    )
    session.commit()
    return serialize_goal(goal)


@router.get("/goals/{goal_id}/baselines", response_model=list[PlanBaselineRead])
def get_baselines(goal_id: int, session: Session = Depends(get_db)) -> list[PlanBaselineRead]:
    goal = goal_service.get_goal(session, goal_id)
    baselines = goal_service.get_baselines(session, goal)
    return [PlanBaselineRead.model_validate(b) for b in baselines]


def serialize_roadmap(roadmap: roadmap_service.Roadmap) -> GoalRoadmapRead:
    return GoalRoadmapRead(
        category=roadmap.category,
        start_date=roadmap.start_date,
        goal_date=roadmap.goal_date,
        today_date=roadmap.today_date,
        progress_ratio=roadmap.progress_ratio,
        is_achieved=roadmap.is_achieved,
        planned_points=[
            RoadmapPointRead(date=p.date, ratio=p.ratio) for p in roadmap.planned_points
        ],
        actual_points=[RoadmapPointRead(date=p.date, ratio=p.ratio) for p in roadmap.actual_points],
        footprint_dates=[
            RoadmapFootprintRead(date=f.date, has_input=f.has_input)
            for f in roadmap.footprint_dates
        ],
        replan_marks=[RoadmapPointRead(date=p.date, ratio=p.ratio) for p in roadmap.replan_marks],
        feedback_marks=roadmap.feedback_marks,
        buffer_dates=roadmap.buffer_dates,
        overrun_days=roadmap.overrun_days,
        vocab_mastery=(
            RoadmapVocabMasteryRead(**vars(roadmap.vocab_mastery))
            if roadmap.vocab_mastery is not None
            else None
        ),
    )


@router.get("/goals/{goal_id}/roadmap", response_model=GoalRoadmapRead)
def get_goal_roadmap(goal_id: int, session: Session = Depends(get_db)) -> GoalRoadmapRead:
    """道のりマップの詳細版（開発Todo_道のりマップ_v1.0.md §0 U1・U12・U15）。"""
    goal = goal_service.get_goal(session, goal_id)
    today = goal_service.resolve_today(session)
    treat_holiday_as_buffer = goal_service.resolve_treat_holiday_as_buffer(session)
    roadmap = roadmap_service.get_roadmap(session, goal, today, treat_holiday_as_buffer)
    return serialize_roadmap(roadmap)


# --- 試験科目 ---


@router.post(
    "/goals/{goal_id}/subjects", response_model=SubjectRead, status_code=status.HTTP_201_CREATED
)
def create_subject(
    goal_id: int, payload: SubjectCreate, session: Session = Depends(get_db)
) -> SubjectRead:
    goal = goal_service.get_goal(session, goal_id)
    subject = subject_service.create_subject(session, goal, **payload.model_dump())
    session.commit()
    return serialize_subject(subject)


@router.patch("/subjects/{subject_id}", response_model=SubjectRead)
def update_subject(
    subject_id: int, payload: SubjectUpdate, session: Session = Depends(get_db)
) -> SubjectRead:
    subject = subject_service.get_subject(session, subject_id)
    subject_service.update_subject(session, subject, **payload.model_dump(exclude_unset=True))
    session.commit()
    return serialize_subject(subject)


@router.delete("/subjects/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_subject(subject_id: int, session: Session = Depends(get_db)) -> None:
    subject = subject_service.get_subject(session, subject_id)
    subject_service.delete_subject(session, subject)
    session.commit()


@router.post("/subjects/{subject_id}/fix-date", response_model=SubjectRead)
def fix_subject_date(
    subject_id: int, payload: SubjectFixDateRequest, session: Session = Depends(get_db)
) -> SubjectRead:
    subject = subject_service.get_subject(session, subject_id)
    subject_service.fix_exam_date(session, subject, payload.exam_date_fixed)
    session.commit()
    return serialize_subject(subject)


# --- 教材（新規作成のみ。個別操作は materials.py） ---


@router.post(
    "/goals/{goal_id}/materials", response_model=MaterialRead, status_code=status.HTTP_201_CREATED
)
def create_material(
    goal_id: int, payload: MaterialCreate, session: Session = Depends(get_db)
) -> MaterialRead:
    goal = goal_service.get_goal(session, goal_id)
    material = material_service.create_material(session, goal, **payload.model_dump())
    session.commit()
    return serialize_material(session, material)


# --- 書籍（新規作成のみ。個別操作は books.py） ---


@router.post("/goals/{goal_id}/book", response_model=BookRead, status_code=status.HTTP_201_CREATED)
def create_book(goal_id: int, payload: BookCreate, session: Session = Depends(get_db)) -> BookRead:
    goal = goal_service.get_goal(session, goal_id)
    book = book_service.create_book(session, goal, **payload.model_dump())
    session.commit()
    return serialize_book(session, book)


# --- 案件情報（作成・更新とも目標配下のネストパスに統一。bookと異なり
# --- 独立した /work-assignments/{id} は設けない。データ構造編6.2） ---


@router.post(
    "/goals/{goal_id}/work-assignment",
    response_model=WorkAssignmentRead,
    status_code=status.HTTP_201_CREATED,
)
def create_work_assignment(
    goal_id: int, payload: WorkAssignmentCreate, session: Session = Depends(get_db)
) -> WorkAssignmentRead:
    goal = goal_service.get_goal(session, goal_id)
    work_assignment = work_service.create_work_assignment(session, goal, **payload.model_dump())
    session.commit()
    return serialize_work_assignment(session, work_assignment)


@router.patch("/goals/{goal_id}/work-assignment", response_model=WorkAssignmentRead)
def update_work_assignment(
    goal_id: int, payload: WorkAssignmentUpdate, session: Session = Depends(get_db)
) -> WorkAssignmentRead:
    goal = goal_service.get_goal(session, goal_id)
    if goal.work_assignment is None:
        raise NotFoundError("WorkAssignment", goal_id)
    work_assignment = work_service.update_work_assignment(
        session, goal.work_assignment, **payload.model_dump(exclude_unset=True)
    )
    session.commit()
    return serialize_work_assignment(session, work_assignment)


# --- チームメンバー（作成のみ目標配下のネストパス。個別の更新・削除・無効化は
# --- work_members.py。一覧取得は専用エンドポイントを設けず、上記GET /goals/{id}の
# --- WorkAssignmentRead.membersへの埋め込みで代替する。要件定義書6.11） ---


@router.post(
    "/goals/{goal_id}/work-assignment/members",
    response_model=WorkMemberRead,
    status_code=status.HTTP_201_CREATED,
)
def create_work_member(
    goal_id: int, payload: WorkMemberCreate, session: Session = Depends(get_db)
) -> WorkMemberRead:
    goal = goal_service.get_goal(session, goal_id)
    if goal.work_assignment is None:
        raise NotFoundError("WorkAssignment", goal_id)
    member = work_member_service.create_work_member(
        session, goal.work_assignment, **payload.model_dump()
    )
    session.commit()
    return serialize_work_member(member)


# --- 負荷プロファイル ---


@router.get("/goals/{goal_id}/load-profiles", response_model=list[LoadProfileRead])
def list_load_profiles(goal_id: int, session: Session = Depends(get_db)) -> list[LoadProfileRead]:
    goal = goal_service.get_goal(session, goal_id)
    profiles = goal_service_load_profile.list_load_profiles(session, goal)
    return [LoadProfileRead.model_validate(p) for p in profiles]


@router.post(
    "/goals/{goal_id}/load-profiles",
    response_model=LoadProfileRead,
    status_code=status.HTTP_201_CREATED,
)
def create_load_profile(
    goal_id: int, payload: LoadProfileCreate, session: Session = Depends(get_db)
) -> LoadProfileRead:
    goal = goal_service.get_goal(session, goal_id)
    profile = goal_service_load_profile.create_load_profile(session, goal, **payload.model_dump())
    session.commit()
    return LoadProfileRead.model_validate(profile)


@router.patch("/load-profiles/{load_profile_id}", response_model=LoadProfileRead)
def update_load_profile(
    load_profile_id: int, payload: LoadProfileUpdate, session: Session = Depends(get_db)
) -> LoadProfileRead:
    profile = goal_service_load_profile.get_load_profile(session, load_profile_id)
    goal_service_load_profile.update_load_profile(
        session, profile, **payload.model_dump(exclude_unset=True)
    )
    session.commit()
    return LoadProfileRead.model_validate(profile)


@router.delete("/load-profiles/{load_profile_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_load_profile(load_profile_id: int, session: Session = Depends(get_db)) -> None:
    profile = goal_service_load_profile.get_load_profile(session, load_profile_id)
    goal_service_load_profile.delete_load_profile(session, profile)
    session.commit()
