import { t } from '../../locales/t'
import { Card } from '../../components/Card'
import type { DashboardRead } from '../../api/dashboard'
import { groupByGoal } from '../../utils/groupByGoal'
import { CHARACTER_ICONS } from '../../constants/characterIcons'

type TodayQuotaSectionProps = {
  todayQuota: DashboardRead['today_quota']
  availableSlotNames: DashboardRead['available_slot_names']
  isBufferDay: boolean
}

/** 本日のノルマ（仕様書6.1「進行中の全教材について、目標分量・目標時間・
 * 使用予定スロット・現在周回を一覧」）。 */
export function TodayQuotaSection({
  todayQuota,
  availableSlotNames,
  isBufferDay,
}: TodayQuotaSectionProps) {
  const goalGroups = groupByGoal(todayQuota)

  return (
    <Card>
      <h2 className="mb-2 font-medium text-text-primary">{t('dashboard.todayQuota.title')}</h2>
      {isBufferDay && (
        <p className="mb-2 flex items-center gap-2 text-sm text-warning-text-subtle">
          <img src={CHARACTER_ICONS.buffer} alt="" className="h-6 w-6 shrink-0" />
          {t('dashboard.todayQuota.bufferDayNotice')}
        </p>
      )}
      {todayQuota.length === 0 ? (
        <p className="text-sm text-text-faint">{t('dashboard.todayQuota.empty')}</p>
      ) : (
        goalGroups.map((group) => (
          <div key={group.goalId} className="mb-3 last:mb-0">
            {goalGroups.length > 1 && (
              <h3 className="mb-1 font-medium text-text-primary">{group.goalName}</h3>
            )}
            <ul className="divide-y divide-border">
              {group.items.map((item) => (
                <li
                  key={item.material_id}
                  className="flex items-center justify-between py-2 text-sm"
                >
                  <div>
                    <p className="text-text-primary">{item.material_name}</p>
                    <p className="text-text-faint">
                      {t('dashboard.todayQuota.cycleLabel', {
                        current: item.current_cycle,
                        planned: item.planned_cycles,
                      })}
                    </p>
                  </div>
                  <div className="text-right text-text-secondary">
                    <p>
                      {isBufferDay ? 0 : Math.round(item.daily_quota * 10) / 10}
                      {item.unit_label}
                    </p>
                    <p className="text-text-faint">
                      {item.target_minutes === null || isBufferDay
                        ? t('dashboard.todayQuota.targetMinutesUnavailable')
                        : `${Math.round(item.target_minutes)}${t('common.unit.minutes')}`}
                    </p>
                  </div>
                </li>
              ))}
            </ul>
          </div>
        ))
      )}
      {availableSlotNames.length > 0 && (
        <p className="mt-3 text-xs text-text-faint">
          {t('dashboard.todayQuota.availableSlots')}: {availableSlotNames.join(t('common.listSeparator'))}
        </p>
      )}
    </Card>
  )
}
