import { useQuery } from '@tanstack/react-query'
import { t } from '../locales/t'
import { apiErrorMessage } from '../api/client'
import { getSettings } from '../api/settings'
import { CollapsibleSection } from '../components/CollapsibleSection'
import { AiConnectionSection } from '../features/settings/AiConnectionSection'
import { MilestoneThresholdSection } from '../features/settings/MilestoneThresholdSection'
import { OnThisDaySettingsSection } from '../features/settings/OnThisDaySettingsSection'
import { QuickRecordSettingsSection } from '../features/settings/QuickRecordSettingsSection'
import { VocabMasterySettingsSection } from '../features/settings/VocabMasterySettingsSection'
import { PromptDegradationSection } from '../features/settings/PromptDegradationSection'
import { DisplaySection } from '../features/settings/DisplaySection'
import { DesktopSection } from '../features/settings/DesktopSection'
import { LogSection } from '../features/settings/LogSection'
import { PromptTemplateSection } from '../features/settings/PromptTemplateSection'
import { DayTypeDefaultsCard } from '../features/settings/DayTypeDefaultsCard'
import { DayBoundaryHourCard } from '../features/settings/DayBoundaryHourCard'
import { SystemInfoSection } from '../features/settings/SystemInfoSection'
import { DataManagementSection } from '../features/settings/DataManagementSection'
import { PublishSettingsSection } from '../features/settings/PublishSettingsSection'
import { QUERY_KEYS } from '../constants/queryKeys'

/** SC-11 設定（仕様書6.11「全ての設定項目は画面上から変更可能とする」）。
 *
 * 各設定区画はアコーディオン化し既定で折りたたむ（2026-12、設定画面の簡素化。利用者依頼
 * 「UIは極力シンプルに」）。初期表示の縦スクロールを短くするためで、画面上部のリンク
 * （学習環境の設定・システム情報・データ管理・Web公開設定への遷移）もこれに合わせて
 * 区画の1つとしてこの画面内へ統合し、専用ページ・専用ルートは廃止した。
 * 既存の`CollapsibleSection`（明示操作まで中身をレンダーしない既定折りたたみ部品）を
 * そのまま再利用する（CLAUDE.md DRYの原則。新規の開閉コンポーネントは作らない）。 */
export function SettingsPage() {
  const settingsQuery = useQuery({ queryKey: QUERY_KEYS.settings(), queryFn: getSettings })

  if (settingsQuery.isLoading) {
    return <p className="p-6 text-sm text-text-faint">{t('common.loading')}</p>
  }
  if (settingsQuery.isError || !settingsQuery.data) {
    return <p className="p-6 text-sm text-danger-text">{apiErrorMessage(settingsQuery.error)}</p>
  }

  const settings = settingsQuery.data
  const closeLabel = t('common.action.close')

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-3 p-4">
      <h1 className="text-xl font-semibold text-text-primary">{t('settings.title')}</h1>

      <CollapsibleSection title={t('settings.aiConnection.title')} hiddenTitle={closeLabel}>
        <AiConnectionSection settings={settings} />
      </CollapsibleSection>
      <CollapsibleSection title={t('settings.milestoneThreshold.title')} hiddenTitle={closeLabel}>
        <MilestoneThresholdSection settings={settings} />
      </CollapsibleSection>
      <CollapsibleSection title={t('settings.onThisDay.title')} hiddenTitle={closeLabel}>
        <OnThisDaySettingsSection settings={settings} />
      </CollapsibleSection>
      <CollapsibleSection title={t('settings.quickRecord.title')} hiddenTitle={closeLabel}>
        <QuickRecordSettingsSection settings={settings} />
      </CollapsibleSection>
      <CollapsibleSection title={t('settings.vocabMastery.title')} hiddenTitle={closeLabel}>
        <VocabMasterySettingsSection settings={settings} />
      </CollapsibleSection>
      <CollapsibleSection title={t('settings.promptDegradation.title')} hiddenTitle={closeLabel}>
        <PromptDegradationSection settings={settings} />
      </CollapsibleSection>
      <CollapsibleSection title={t('settings.display.title')} hiddenTitle={closeLabel}>
        <DisplaySection settings={settings} />
      </CollapsibleSection>
      <CollapsibleSection title={t('settings.desktop.title')} hiddenTitle={closeLabel}>
        <DesktopSection settings={settings} />
      </CollapsibleSection>
      <CollapsibleSection title={t('settings.promptTemplate.title')} hiddenTitle={closeLabel}>
        <PromptTemplateSection />
      </CollapsibleSection>
      <CollapsibleSection title={t('resources.dayTypeDefaults.title')} hiddenTitle={closeLabel}>
        <DayTypeDefaultsCard />
      </CollapsibleSection>
      <CollapsibleSection title={t('resources.dayBoundaryHour.title')} hiddenTitle={closeLabel}>
        <DayBoundaryHourCard />
      </CollapsibleSection>
      <CollapsibleSection title={t('settings.log.title')} hiddenTitle={closeLabel}>
        <LogSection settings={settings} />
      </CollapsibleSection>
      <CollapsibleSection title={t('systemInfo.title')} hiddenTitle={closeLabel}>
        <SystemInfoSection />
      </CollapsibleSection>
      <CollapsibleSection title={t('dataManagement.title')} hiddenTitle={closeLabel}>
        <DataManagementSection />
      </CollapsibleSection>
      <CollapsibleSection title={t('publish.title')} hiddenTitle={closeLabel}>
        <PublishSettingsSection />
      </CollapsibleSection>
    </div>
  )
}
