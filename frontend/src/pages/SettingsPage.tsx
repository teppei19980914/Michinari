import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { t } from '../locales/t'
import { ROUTES } from '../constants/routes'
import { apiErrorMessage } from '../api/client'
import { getSettings } from '../api/settings'
import { AiConnectionSection } from '../features/settings/AiConnectionSection'
import { ThresholdSection } from '../features/settings/ThresholdSection'
import { MilestoneThresholdSection } from '../features/settings/MilestoneThresholdSection'
import { OnThisDaySettingsSection } from '../features/settings/OnThisDaySettingsSection'
import { QuickRecordSettingsSection } from '../features/settings/QuickRecordSettingsSection'
import { VocabMasterySettingsSection } from '../features/settings/VocabMasterySettingsSection'
import { PromptDegradationSection } from '../features/settings/PromptDegradationSection'
import { DisplaySection } from '../features/settings/DisplaySection'
import { DesktopSection } from '../features/settings/DesktopSection'
import { LogSection } from '../features/settings/LogSection'
import { PromptTemplateSection } from '../features/settings/PromptTemplateSection'
import { QUERY_KEYS } from '../constants/queryKeys'

/** SC-11 設定（仕様書6.11「全ての設定項目は画面上から変更可能とする」）。 */
export function SettingsPage() {
  const settingsQuery = useQuery({ queryKey: QUERY_KEYS.settings(), queryFn: getSettings })

  if (settingsQuery.isLoading) {
    return <p className="p-6 text-sm text-text-faint">{t('common.loading')}</p>
  }
  if (settingsQuery.isError || !settingsQuery.data) {
    return <p className="p-6 text-sm text-danger-text">{apiErrorMessage(settingsQuery.error)}</p>
  }

  const settings = settingsQuery.data

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-4 p-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold text-text-primary">{t('settings.title')}</h1>
        <div className="flex gap-4">
          <Link to={ROUTES.resources} className="text-sm text-accent hover:underline">
            {t('settings.resourcesLink')}
          </Link>
          <Link to={ROUTES.settingsSystemInfo} className="text-sm text-accent hover:underline">
            {t('settings.systemInfoLink')}
          </Link>
          <Link to={ROUTES.settingsData} className="text-sm text-accent hover:underline">
            {t('settings.dataManagementLink')}
          </Link>
          <Link to={ROUTES.settingsPublish} className="text-sm text-accent hover:underline">
            {t('settings.publishLink')}
          </Link>
        </div>
      </div>
      <AiConnectionSection settings={settings} />
      <ThresholdSection settings={settings} />
      <MilestoneThresholdSection settings={settings} />
      <OnThisDaySettingsSection settings={settings} />
      <QuickRecordSettingsSection settings={settings} />
      <VocabMasterySettingsSection settings={settings} />
      <PromptDegradationSection settings={settings} />
      <DisplaySection settings={settings} />
      <DesktopSection settings={settings} />
      <PromptTemplateSection />
      <LogSection settings={settings} />
    </div>
  )
}
