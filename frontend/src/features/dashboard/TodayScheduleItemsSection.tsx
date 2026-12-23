import { t } from '../../locales/t'
import { Card } from '../../components/Card'
import type { DashboardRead } from '../../api/dashboard'
import { groupByGoal } from '../../utils/groupByGoal'

type TodayScheduleItemsSectionProps = {
  todayScheduleItems: DashboardRead['today_schedule_items']
  availableSlotNames: DashboardRead['available_slot_names']
}

/** 本日の作業項目（開発Todo_資格試験教材分量廃止・スケジュール統合_v1.0 D-03）。数量
 * （目標分量・目標時間・現在周回）は廃止し、本日が計画期間に含まれる・遅延している
 * スケジュール項目（ScheduleItem）の一覧を表示する。 */
export function TodayScheduleItemsSection({
  todayScheduleItems,
  availableSlotNames,
}: TodayScheduleItemsSectionProps) {
  const goalGroups = groupByGoal(todayScheduleItems)

  return (
    <Card>
      <h2 className="mb-2 font-medium text-text-primary">{t('dashboard.todaySchedule.title')}</h2>
      {todayScheduleItems.length === 0 ? (
        <p className="text-sm text-text-faint">{t('dashboard.todaySchedule.empty')}</p>
      ) : (
        goalGroups.map((group) => (
          <div key={group.goalId} className="mb-3 last:mb-0">
            {goalGroups.length > 1 && (
              <h3 className="mb-1 font-medium text-text-primary">{group.goalName}</h3>
            )}
            <ul className="divide-y divide-border">
              {group.items.map((item) => (
                <li
                  key={item.schedule_item_id}
                  className="flex items-center justify-between py-2 text-sm"
                >
                  <p className="text-text-primary">{item.title}</p>
                  <p className="text-text-faint">{t(`schedule.status.${item.status}`)}</p>
                </li>
              ))}
            </ul>
          </div>
        ))
      )}
      {availableSlotNames.length > 0 && (
        <p className="mt-3 text-xs text-text-faint">
          {t('dashboard.todaySchedule.availableSlots')}: {availableSlotNames.join(t('common.listSeparator'))}
        </p>
      )}
    </Card>
  )
}
