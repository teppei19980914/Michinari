import { t } from '../../locales/t'
import { Card } from '../../components/Card'
import type { PublishHistoryRead } from '../../api/publish'
import { publishTargetKey } from './publishTargetKey'

/** 公開停止の履行履歴（読み取り専用、開発Todo_Web公開_v1.0 単位4）。 */
export function PublishHistorySection({ history }: { history: PublishHistoryRead[] }) {
  return (
    <Card className="flex flex-col gap-2">
      <h2 className="font-medium text-text-primary">{t('publish.history.title')}</h2>
      {history.length === 0 ? (
        <p className="text-sm text-text-faint">{t('publish.history.empty')}</p>
      ) : (
        <ul className="flex flex-col gap-1 text-sm text-text-secondary">
          {history.map((row) => (
            <li
              key={`${publishTargetKey(row.target_type, row.local_id)}:${row.changed_at}`}
              className="flex gap-3"
            >
              <span className="text-text-faint">
                {new Date(row.changed_at).toLocaleString()}
              </span>
              <span className="text-text-primary">
                {row.target_label
                  ? t('publish.history.targetWithLabel', {
                      goalName: row.goal_name,
                      targetLabel: row.target_label,
                    })
                  : row.goal_name}
              </span>
              <span>{t(`publish.history.reason.${row.reason}`)}</span>
            </li>
          ))}
        </ul>
      )}
    </Card>
  )
}
