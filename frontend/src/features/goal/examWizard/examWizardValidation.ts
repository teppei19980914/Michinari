/** 資格ウィザードの各ステップで「次へ」を許可するかどうかの判定（CODING_RULES.md
 * 「フロントの分岐は.tsへ切り出す」）。activate時に科目・教材が1件以上必要という
 * バックエンドの制約（goal_service.activate_goal）を、ウィザードの途中で早めに伝える。 */
import type { PassingScoreFormState } from '../passingScore'
import type { ExamMaterialDraft, ExamSubjectDraft } from './examWizardDrafts'

/** 合格基準の入力整合性を、サーバ側(subject_service._validate_passing_score)と同じ
 * ルールで先回りチェックする（得点>満点、素点方式での満点未入力などをStep2内で止める）。 */
export function isPassingScoreDraftValid(score: PassingScoreFormState): boolean {
  if (score.type === 'RAW_SCORE') {
    if (score.rawScoreValue === '' && score.rawMaxValue === '') {
      return true
    }
    if (score.rawScoreValue === '' || score.rawMaxValue === '') {
      return false
    }
    const max = Number(score.rawMaxValue)
    const raw = Number(score.rawScoreValue)
    return max > 0 && raw >= 0 && raw <= max
  }
  if (score.percentValue === '') {
    return true
  }
  const value = Number(score.percentValue)
  return value >= 0 && value <= 100
}

export function isSubjectDraftValid(draft: ExamSubjectDraft): boolean {
  if (draft.name.trim() === '') {
    return false
  }
  if (!isPassingScoreDraftValid(draft.passingScore)) {
    return false
  }
  if (draft.examDateType === 'RANGE') {
    return draft.examDateFrom !== '' && draft.examDateTo !== ''
  }
  return draft.examDateFixed !== ''
}

export function canProceedFromSubjects(subjects: ExamSubjectDraft[]): boolean {
  return subjects.length > 0 && subjects.every(isSubjectDraftValid)
}

export function isMaterialDraftValid(draft: ExamMaterialDraft): boolean {
  return draft.name.trim() !== '' && draft.subjectNames.length > 0
}

export function canProceedFromMaterials(materials: ExamMaterialDraft[]): boolean {
  return materials.length > 0 && materials.every(isMaterialDraftValid)
}
