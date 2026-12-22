import { subjectiveScaleFromNormalized } from './qualityInput'
import type { ActiveExamMaterial } from '../../api/goals'
import type { StudyLogInput } from '../../api/records'
import type { components } from '../../types/api.d.ts'

type StudyLogRead = components['schemas']['StudyLogRead']

/** 実績入力欄の1教材分の入力状態（文字列で保持し、送信直前に数値へ変換する）。
 *
 * 投下時間は教材ごとの合計分を1つの欄に入力する単純な積み上げ方式とする
 * （2026-12、開発Todo_資格目標スロット撤廃_v1.0。時間枠別の内訳はREADING専用として残る）。
 * 分量・周回は教材分量廃止（開発Todo_資格試験教材分量廃止・スケジュール統合_v1.0 D-04）に伴い
 * 持たない。 */
export type StudyLogFormValue = {
  minutes: string
  qualityValue: string
}

const EMPTY_VALUE: StudyLogFormValue = {
  minutes: '',
  qualityValue: '',
}

/**
 * 実績入力欄の初期値を組み立てる。既存の学習実績（進捗のみ登録済からの継続・昇格）があれば、
 * その値で上書きする。主観的手応えはDBには正規化値（20〜100）で保存されているため、
 * 選択欄用に1〜5へ逆変換する（qualityInput.subjectiveScaleFromNormalized）。
 */
export function initStudyLogFormValues(
  examMaterials: ActiveExamMaterial[],
  existingLogs: StudyLogRead[],
): Record<number, StudyLogFormValue> {
  const existingByMaterial = new Map(existingLogs.map((log) => [log.material_id, log]))
  const result: Record<number, StudyLogFormValue> = {}

  for (const item of examMaterials) {
    const existing = existingByMaterial.get(item.material_id)
    if (!existing) {
      result[item.material_id] = { ...EMPTY_VALUE }
      continue
    }
    const quality =
      existing.quality_value === null
        ? ''
        : item.quality_metric_type === 'SUBJECTIVE'
          ? String(subjectiveScaleFromNormalized(existing.quality_value) ?? '')
          : String(existing.quality_value)
    result[item.material_id] = {
      minutes: existing.minutes_spent === null ? '' : String(existing.minutes_spent),
      qualityValue: quality,
    }
  }
  return result
}

/** 入力欄に何かしら値が入っているか（一度も触れていない教材のみ確定不可、等の判定に使う）。 */
export function hasAnyStudyLogInput(values: Record<number, StudyLogFormValue>): boolean {
  return Object.values(values).some((v) => v.minutes.trim() !== '' || v.qualityValue.trim() !== '')
}

/**
 * 送信用ペイロードを組み立てる。投下時間・品質指標のいずれも未入力の教材（今日その教材に
 * 触れていない）は送信対象から除外する。
 */
export function buildStudyLogPayload(values: Record<number, StudyLogFormValue>): StudyLogInput[] {
  return Object.entries(values)
    .filter(([, value]) => value.minutes.trim() !== '' || value.qualityValue.trim() !== '')
    .map(([materialId, value]) => ({
      material_id: Number(materialId),
      minutes: value.minutes.trim() === '' ? null : Number(value.minutes),
      quality_value: value.qualityValue.trim() === '' ? null : Number(value.qualityValue),
    }))
}
