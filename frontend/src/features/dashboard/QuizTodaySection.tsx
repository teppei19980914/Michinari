import { Link } from 'react-router-dom'
import { t } from '../../locales/t'
import { Card } from '../../components/Card'
import { Button } from '../../components/Button'
import { ROUTES } from '../../constants/routes'

/** 今日の復習クイズの件数（開発Todo_復習クイズ_v1.0、仕様書6.1.6）。今日の復習は資格試験
 * 目標に限り、選択中の目標のクイズのみを数える（仕様変更2026-12-03、目標の絞り込み）。
 * 0件の場合は表示しない。 */
export function QuizTodaySection({ goalId, count }: { goalId: number; count: number }) {
  if (count === 0) {
    return null
  }

  return (
    <Card className="flex items-center justify-between gap-3">
      <div>
        <h2 className="font-medium text-text-primary">{t('quiz.dashboardTitle')}</h2>
        <p className="text-sm text-text-faint">{t('quiz.dashboardCount', { count })}</p>
      </div>
      <Link to={ROUTES.quiz(goalId)}>
        <Button>{t('quiz.startButton')}</Button>
      </Link>
    </Card>
  )
}
