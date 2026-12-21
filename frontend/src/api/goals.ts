import { apiClient } from './client'
import type { components } from '../types/api.d.ts'

export type GoalRead = components['schemas']['GoalRead']
export type GoalDetailRead = components['schemas']['GoalDetailRead']
export type GoalCreate = components['schemas']['GoalCreate']
export type GoalUpdate = components['schemas']['GoalUpdate']
export type GoalResumeRead = components['schemas']['GoalResumeRead']
export type SlotAllocationRead = components['schemas']['SlotAllocationRead']
export type SlotAllocationUpdate = components['schemas']['SlotAllocationUpdate']
export type SubjectRead = components['schemas']['SubjectRead']
export type SubjectCreate = components['schemas']['SubjectCreate']
export type SubjectUpdate = components['schemas']['SubjectUpdate']
export type MaterialRead = components['schemas']['MaterialRead']
export type MaterialCreate = components['schemas']['MaterialCreate']
export type MaterialUpdate = components['schemas']['MaterialUpdate']
export type LoadProfileRead = components['schemas']['LoadProfileRead']
export type LoadProfileCreate = components['schemas']['LoadProfileCreate']
export type LoadProfileUpdate = components['schemas']['LoadProfileUpdate']
export type GoalCategory = components['schemas']['GoalCategory']
export type BookRead = components['schemas']['BookRead']
export type BookCreate = components['schemas']['BookCreate']
export type BookUpdate = components['schemas']['BookUpdate']
export type WorkAssignmentRead = components['schemas']['WorkAssignmentRead']
export type WorkAssignmentCreate = components['schemas']['WorkAssignmentCreate']
export type WorkAssignmentUpdate = components['schemas']['WorkAssignmentUpdate']
export type WorkEvaluationRole = components['schemas']['WorkEvaluationRole']
export type WorkMemberRead = components['schemas']['WorkMemberRead']
export type WorkMemberCreate = components['schemas']['WorkMemberCreate']
export type WorkMemberUpdate = components['schemas']['WorkMemberUpdate']
export type GoalRoadmapRead = components['schemas']['GoalRoadmapRead']
export type RoadmapVocabMasteryRead = components['schemas']['RoadmapVocabMasteryRead']

/** 進行中の読書目標とその書籍（listActiveReadingBooksの戻り）。 */
export type ActiveReadingBook = { goal: GoalRead; book: BookRead }
/** 読了・中断した読書目標とその書籍（listCompletedReadingBooksの戻り）。本棚（SC-18）で使う。 */
export type CompletedReadingBook = { goal: GoalRead; book: BookRead }
/** 進行中の仕事目標とその案件（listActiveWorkAssignmentsの戻り）。 */
export type ActiveWorkAssignment = { goal: GoalRead; workAssignment: WorkAssignmentRead }
/** 進行中の資格試験目標に属する有効な教材（listActiveExamMaterialsの戻り）。実績入力欄
 * （日次報告・進捗のみ登録）の対象教材一覧に使う。分量・ノルマは持たない
 * （開発Todo_資格試験教材分量廃止・スケジュール統合_v1.0 D-02・D-03）。 */
export type ActiveExamMaterial = {
  goal_id: number
  goal_name: string
  material_id: number
  material_name: string
  quality_metric_type: MaterialRead['quality_metric_type']
}

export function listGoals(): Promise<GoalRead[]> {
  return apiClient.get<GoalRead[]>('/goals')
}

export function createGoal(payload: GoalCreate): Promise<GoalRead> {
  return apiClient.post<GoalRead>('/goals', payload)
}

export function getGoal(goalId: number): Promise<GoalDetailRead> {
  return apiClient.get<GoalDetailRead>(`/goals/${goalId}`)
}

/** 道のりマップの詳細版（開発Todo_道のりマップ_v1.0.md §3.4 F-06）。 */
export function getGoalRoadmap(goalId: number): Promise<GoalRoadmapRead> {
  return apiClient.get<GoalRoadmapRead>(`/goals/${goalId}/roadmap`)
}

export function updateGoal(goalId: number, payload: GoalUpdate): Promise<GoalRead> {
  return apiClient.patch<GoalRead>(`/goals/${goalId}`, payload)
}

export function deleteGoal(goalId: number): Promise<void> {
  return apiClient.delete<void>(`/goals/${goalId}`)
}

export function archiveGoal(goalId: number): Promise<GoalRead> {
  return apiClient.patch<GoalRead>(`/goals/${goalId}/archive`)
}

export function unarchiveGoal(goalId: number): Promise<GoalRead> {
  return apiClient.patch<GoalRead>(`/goals/${goalId}/unarchive`)
}

export function activateGoal(goalId: number): Promise<GoalRead> {
  return apiClient.post<GoalRead>(`/goals/${goalId}/activate`)
}

export function pauseGoal(goalId: number): Promise<GoalRead> {
  return apiClient.post<GoalRead>(`/goals/${goalId}/pause`)
}

/** 一時停止・中断・完了から再開する。資格試験の再計画の警告は warnings で返る（開発Todo 1-5）。 */
export function resumeGoal(goalId: number): Promise<GoalResumeRead> {
  return apiClient.post<GoalResumeRead>(`/goals/${goalId}/resume`)
}

/** 完了する（実行中→完了。読書では「読了」と表示する、開発Todo 1-3）。 */
export function completeGoal(goalId: number): Promise<GoalRead> {
  return apiClient.post<GoalRead>(`/goals/${goalId}/complete`)
}

/** 中断する（実行中・一時停止→中断。仕事では「中止・打ち切り」と表示する、開発Todo 1-3）。 */
export function abandonGoal(goalId: number): Promise<GoalRead> {
  return apiClient.post<GoalRead>(`/goals/${goalId}/abandon`)
}

export function createSubject(goalId: number, payload: SubjectCreate): Promise<SubjectRead> {
  return apiClient.post<SubjectRead>(`/goals/${goalId}/subjects`, payload)
}

export function updateSubject(subjectId: number, payload: SubjectUpdate): Promise<SubjectRead> {
  return apiClient.patch<SubjectRead>(`/subjects/${subjectId}`, payload)
}

export function deleteSubject(subjectId: number): Promise<void> {
  return apiClient.delete<void>(`/subjects/${subjectId}`)
}

export function fixSubjectDate(subjectId: number, examDateFixed: string): Promise<SubjectRead> {
  return apiClient.post<SubjectRead>(`/subjects/${subjectId}/fix-date`, {
    exam_date_fixed: examDateFixed,
  })
}

export function createMaterial(goalId: number, payload: MaterialCreate): Promise<MaterialRead> {
  return apiClient.post<MaterialRead>(`/goals/${goalId}/materials`, payload)
}

export function updateMaterial(
  materialId: number,
  payload: MaterialUpdate,
): Promise<MaterialRead> {
  return apiClient.patch<MaterialRead>(`/materials/${materialId}`, payload)
}

export function deleteMaterial(materialId: number): Promise<void> {
  return apiClient.delete<void>(`/materials/${materialId}`)
}

export function deactivateMaterial(materialId: number): Promise<MaterialRead> {
  return apiClient.post<MaterialRead>(`/materials/${materialId}/deactivate`)
}

export function listLoadProfiles(goalId: number): Promise<LoadProfileRead[]> {
  return apiClient.get<LoadProfileRead[]>(`/goals/${goalId}/load-profiles`)
}

export function createLoadProfile(
  goalId: number,
  payload: LoadProfileCreate,
): Promise<LoadProfileRead> {
  return apiClient.post<LoadProfileRead>(`/goals/${goalId}/load-profiles`, payload)
}

export function updateLoadProfile(
  loadProfileId: number,
  payload: LoadProfileUpdate,
): Promise<LoadProfileRead> {
  return apiClient.patch<LoadProfileRead>(`/load-profiles/${loadProfileId}`, payload)
}

export function deleteLoadProfile(loadProfileId: number): Promise<void> {
  return apiClient.delete<void>(`/load-profiles/${loadProfileId}`)
}

export function createBook(goalId: number, payload: BookCreate): Promise<BookRead> {
  return apiClient.post<BookRead>(`/goals/${goalId}/book`, payload)
}

export function updateBook(bookId: number, payload: BookUpdate): Promise<BookRead> {
  return apiClient.patch<BookRead>(`/books/${bookId}`, payload)
}

/**
 * 進行中の読書目標とその書籍を一覧する（日次報告画面・ダッシュボード補助表示で使用）。
 * バックエンドに一括取得用のエンドポイントが無いため、目標一覧からREADING×ACTIVEを
 * 絞り込み、書籍情報（GoalDetailRead.book）を目標ごとに取得して合成する。進行中の読書目標は
 * 少数（1目標1冊、通常は1〜数件）であることを前提とした構成であり、件数が多い場合はN+1になる
 * （CLAUDE.md パフォーマンスチェックの原則上は望ましくないが、専用集約エンドポイントを
 * 新設するほどの規模ではないと判断した。Phase17実装時の判断）。
 */
export async function listActiveReadingBooks(): Promise<ActiveReadingBook[]> {
  const goals = await listGoals()
  const activeReadingGoals = goals.filter((g) => g.category === 'READING' && g.status === 'ACTIVE')
  const details = await Promise.all(activeReadingGoals.map((g) => getGoal(g.id)))
  return details
    .filter((detail): detail is GoalDetailRead & { book: BookRead } => detail.book !== null)
    .map((detail) => ({ goal: detail, book: detail.book }))
}

/**
 * 読了・中断した読書目標とその書籍を一覧する（本棚 SC-18で使用）。listActiveReadingBooksと
 * 同じ理由でN+1構成を許容する。アーカイブ済みも除外せずに返し、「棚」「しまった本」への
 * 振り分けは呼び出し側（groupCompletedBooks）が行う。
 */
export async function listCompletedReadingBooks(): Promise<CompletedReadingBook[]> {
  const goals = await listGoals()
  const closedReadingGoals = goals.filter(
    (g) =>
      g.category === 'READING' &&
      (g.status === 'CLOSED_WITH_RESULT' || g.status === 'CLOSED_WITHOUT_RESULT'),
  )
  const details = await Promise.all(closedReadingGoals.map((g) => getGoal(g.id)))
  return details
    .filter((detail): detail is GoalDetailRead & { book: BookRead } => detail.book !== null)
    .map((detail) => ({ goal: detail, book: detail.book }))
}

/**
 * 進行中の資格試験目標に属する有効な教材を一覧する（実績入力欄の対象。listActiveReadingBooks
 * と同じ理由でN+1構成を許容する）。
 */
export async function listActiveExamMaterials(): Promise<ActiveExamMaterial[]> {
  const goals = await listGoals()
  const activeExamGoals = goals.filter((g) => g.category === 'EXAM' && g.status === 'ACTIVE')
  const details = await Promise.all(activeExamGoals.map((g) => getGoal(g.id)))
  return details.flatMap((detail) =>
    detail.materials
      .filter((material) => material.is_active)
      .map((material) => ({
        goal_id: detail.id,
        goal_name: detail.name,
        material_id: material.id,
        material_name: material.name,
        quality_metric_type: material.quality_metric_type,
      })),
  )
}

export function createWorkAssignment(
  goalId: number,
  payload: WorkAssignmentCreate,
): Promise<WorkAssignmentRead> {
  return apiClient.post<WorkAssignmentRead>(`/goals/${goalId}/work-assignment`, payload)
}

export function updateWorkAssignment(
  goalId: number,
  payload: WorkAssignmentUpdate,
): Promise<WorkAssignmentRead> {
  return apiClient.patch<WorkAssignmentRead>(`/goals/${goalId}/work-assignment`, payload)
}

/**
 * 進行中の仕事目標とその案件情報を一覧する（listActiveReadingBooksの仕事版、
 * 実装フェーズ分割計画書Phase23。同じ理由でN+1構成を許容する）。
 */
export async function listActiveWorkAssignments(): Promise<ActiveWorkAssignment[]> {
  const goals = await listGoals()
  const activeWorkGoals = goals.filter((g) => g.category === 'WORK' && g.status === 'ACTIVE')
  const details = await Promise.all(activeWorkGoals.map((g) => getGoal(g.id)))
  return details
    .filter(
      (detail): detail is GoalDetailRead & { work_assignment: WorkAssignmentRead } =>
        detail.work_assignment !== null,
    )
    .map((detail) => ({ goal: detail, workAssignment: detail.work_assignment }))
}

export function createWorkMember(goalId: number, payload: WorkMemberCreate): Promise<WorkMemberRead> {
  return apiClient.post<WorkMemberRead>(`/goals/${goalId}/work-assignment/members`, payload)
}

export function updateWorkMember(
  memberId: number,
  payload: WorkMemberUpdate,
): Promise<WorkMemberRead> {
  return apiClient.patch<WorkMemberRead>(`/work-members/${memberId}`, payload)
}

export function deleteWorkMember(memberId: number): Promise<void> {
  return apiClient.delete<void>(`/work-members/${memberId}`)
}

export function deactivateWorkMember(memberId: number): Promise<WorkMemberRead> {
  return apiClient.post<WorkMemberRead>(`/work-members/${memberId}/deactivate`)
}

/** スロット別のリソース配分を取得する（仕様書6.2「リソース配分タブ」）。 */
export function listSlotAllocations(goalId: number): Promise<SlotAllocationRead[]> {
  return apiClient.get<SlotAllocationRead[]>(`/goals/${goalId}/slot-allocations`)
}

/** スロット別のリソース配分を一括更新する（送信しない枠は0分として扱われる）。 */
export function updateSlotAllocations(
  goalId: number,
  payload: SlotAllocationUpdate,
): Promise<SlotAllocationRead[]> {
  return apiClient.put<SlotAllocationRead[]>(`/goals/${goalId}/slot-allocations`, payload)
}
