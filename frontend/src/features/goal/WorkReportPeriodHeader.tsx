/** 読み込んだ報告が「どの対象月の、どの報告月の報告か」を示す見出し（WorkReportTab.tsx）。
 *
 * 表示名（"2026年9月"）は、サーバが報告から組み立てた値を使う。入力欄の値は取得条件であり、
 * 空欄なら前月分が出るため、入力欄の値を表示すると実際の報告と食い違う。 */
import { t } from '../../locales/t'

export function WorkReportPeriodHeader({
  targetLabel,
  reportingLabel,
}: {
  targetLabel: string
  reportingLabel: string
}) {
  return (
    <p className="text-sm font-medium text-text-primary">
      {t('goals.workReport.periodHeaderMonthly', { target: targetLabel, reporting: reportingLabel })}
    </p>
  )
}
