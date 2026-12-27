import type { GoalCategory } from '../../api/goals'
import { CHARACTER_ICONS, type CharacterIconKey } from '../../constants/characterIcons'
import { resolveByGoalCategory } from './goalCategoryVariant'

/**
 * 目標一覧（SC-02）で種別を視覚的に区別するバッジの配色を判定する
 * （配布前改善S-08/S-10）。組み合わせが多く目視確認では漏れるためテスト対象とする。
 *
 * @param category 目標種別
 * @returns バッジに適用するTailwindクラス
 * @example resolveGoalCategoryBadgeClass('READING') // 'bg-emerald-100 text-emerald-800'
 */
export function resolveGoalCategoryBadgeClass(category: GoalCategory): string {
  return resolveByGoalCategory(category, {
    EXAM: 'bg-blue-100 text-blue-800',
    READING: 'bg-emerald-100 text-emerald-800',
    WORK: 'bg-amber-100 text-amber-800',
  })
}

/**
 * ダッシュボードの目標カードを種別ごとに自動着色する左ボーダー（UIリッチ化の見送り項目
 * 「カードの種別別自動着色」の再検討、仕様書1.1改87）。`resolveGoalCategoryBadgeClass`と同じ
 * 色相ファミリー（blue/emerald/amber）を再利用し、新しい意味色を増やさない
 * （目標種別バッジ等「意味を持つ固定色」の例外規定、CODING_RULES.md「置き場所ルール」）。
 *
 * @example resolveGoalCategoryAccentClass('READING') // 'border-l-4 border-l-emerald-500'
 */
export function resolveGoalCategoryAccentClass(category: GoalCategory): string {
  return resolveByGoalCategory(category, {
    EXAM: 'border-l-4 border-l-blue-500',
    READING: 'border-l-4 border-l-emerald-500',
    WORK: 'border-l-4 border-l-amber-500',
  })
}

/**
 * 目標種別に対応するキャラクターアイコン（UI-08/09/10、仕様書v1.1 13.2）の画像URLを返す。
 *
 * @example resolveGoalCategoryIcon('READING') // src/assets/icons/ui-09-reading.png のURL
 */
export function resolveGoalCategoryIcon(category: GoalCategory): string {
  const key = resolveByGoalCategory<CharacterIconKey>(category, {
    EXAM: 'exam',
    READING: 'reading',
    WORK: 'work',
  })
  return CHARACTER_ICONS[key]
}
