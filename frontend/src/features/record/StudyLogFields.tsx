import { t } from '../../locales/t'
import { StudyLogCard } from './StudyLogCard'
import type { StudyLogFormValue } from './studyLogForm'
import type { ActiveExamMaterial } from '../../api/goals'
import { groupByGoal } from '../../utils/groupByGoal'

type StudyLogFieldsProps = {
  examMaterials: ActiveExamMaterial[]
  values: Record<number, StudyLogFormValue>
  onChangeField: (materialId: number, field: keyof StudyLogFormValue, value: string) => void
  /** SC-07専用: 投下時間が任意入力である旨を明示する（仕様書6.6）。 */
  showMinutesOptionalNotice?: boolean
}

/** 実績入力欄（教材別の投下時間・品質指標）。SC-06/SC-07で共有する
 * （仕様書6.5・6.6は同一の入力表を前提としており、CLAUDE.md DRYの原則に従い共通化する）。
 *
 * 教材1件分の入力欄は StudyLogCard.tsx へ切り出してある（CODING_RULES.md「保守性
 * （複雑度）」）。この関数は「出すかどうか」と目標ごとのグルーピングを担う。 */
export function StudyLogFields({
  examMaterials,
  values,
  onChangeField,
  showMinutesOptionalNotice = false,
}: StudyLogFieldsProps) {
  if (examMaterials.length === 0) {
    return <p className="text-sm text-text-faint">{t('dailyReport.studyLog.empty')}</p>
  }

  const goalGroups = groupByGoal(examMaterials)

  return (
    <div className="flex flex-col gap-3">
      {goalGroups.map((group) => (
        <div key={group.goalId} className="flex flex-col gap-3">
          {goalGroups.length > 1 && (
            <h3 className="font-medium text-text-primary">{group.goalName}</h3>
          )}
          {group.items.map((item) => {
            const value = values[item.material_id]
            // 値が未初期化の教材は描画しない（入力欄が非制御へ切り替わってしまうため）。
            if (!value) {
              return null
            }
            return (
              <StudyLogCard
                key={item.material_id}
                item={item}
                value={value}
                onChangeField={onChangeField}
              />
            )
          })}
        </div>
      ))}
      {showMinutesOptionalNotice && (
        <p className="text-xs text-text-faint">{t('progressOnly.minutesOptionalNotice')}</p>
      )}
    </div>
  )
}
