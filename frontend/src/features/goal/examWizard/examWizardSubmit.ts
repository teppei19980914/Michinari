/** ウィザードの各ステップからバックエンドへ反映する処理をまとめる。
 *
 * ウィザードは「戻る」で内容を編集できるため、科目・教材は前回このステップで作成済みの
 * ものがあれば全て削除してから作り直す（更新の差分計算を避けるための単純な設計。
 * 件数は少数のため性能上の問題にはならない）。 */
import {
  createMaterial,
  createSubject,
  deleteMaterial,
  deleteSubject,
  type MaterialRead,
  type SubjectRead,
} from '../../../api/goals'
import {
  buildMaterialCreatePayload,
  buildSubjectCreatePayload,
  type ExamMaterialDraft,
  type ExamSubjectDraft,
} from './examWizardDrafts'

export async function replaceSubjects(
  goalId: number,
  subjects: ExamSubjectDraft[],
  previousIds: number[],
): Promise<SubjectRead[]> {
  for (const id of previousIds) {
    await deleteSubject(id)
  }
  const created: SubjectRead[] = []
  for (const draft of subjects) {
    created.push(await createSubject(goalId, buildSubjectCreatePayload(draft)))
  }
  return created
}

export async function replaceMaterials(
  goalId: number,
  materials: ExamMaterialDraft[],
  previousIds: number[],
  subjectIdByName: Record<string, number>,
  startDate: string,
): Promise<MaterialRead[]> {
  for (const id of previousIds) {
    await deleteMaterial(id)
  }
  const created: MaterialRead[] = []
  for (const draft of materials) {
    created.push(
      await createMaterial(goalId, buildMaterialCreatePayload(draft, subjectIdByName, startDate)),
    )
  }
  return created
}
