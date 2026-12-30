import { useQuery } from '@tanstack/react-query'
import { dateTimeLocaleTag, t } from '../../locales/t'
import { Card } from '../../components/Card'
import { apiErrorMessage } from '../../api/client'
import { getSystemInfo, type SystemInfoRead } from '../../api/systemInfo'
import { QUERY_KEYS } from '../../constants/queryKeys'
import { LogExportSection } from '../systemInfo/LogExportSection'

function LibraryTable({ libraries }: { libraries: SystemInfoRead['backend_libraries'] }) {
  return (
    <table className="w-full text-left text-sm">
      <thead>
        <tr className="text-text-faint">
          <th className="py-1 font-medium">{t('systemInfo.libraryNameLabel')}</th>
          <th className="py-1 font-medium">{t('systemInfo.libraryVersionLabel')}</th>
        </tr>
      </thead>
      <tbody>
        {libraries.map((library) => (
          <tr key={library.name} className="border-t border-border">
            <td className="py-1 text-text-primary">{library.name}</td>
            <td className="py-1 text-text-faint">{library.version}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

/** SC-15 システム情報（仕様書6.14）。設定画面のアコーディオン1区画として表示する
 * （2026-12、設定画面の簡素化。旧ResourceSettingsPageと同様、専用ページ・専用ルートは廃止）。 */
export function SystemInfoSection() {
  const systemInfoQuery = useQuery({ queryKey: QUERY_KEYS.systemInfo(), queryFn: getSystemInfo })

  if (systemInfoQuery.isLoading) {
    return <p className="p-6 text-sm text-text-faint">{t('common.loading')}</p>
  }
  if (systemInfoQuery.isError || !systemInfoQuery.data) {
    return <p className="p-6 text-sm text-danger-text">{apiErrorMessage(systemInfoQuery.error)}</p>
  }

  const systemInfo = systemInfoQuery.data

  return (
    <div className="flex flex-col gap-4">
      <h2 className="text-lg font-semibold text-text-primary">{t('systemInfo.title')}</h2>

      <Card className="flex flex-col gap-1 text-sm">
        <p>
          <span className="text-text-faint">{t('systemInfo.appVersionLabel')}: </span>
          <span className="text-text-primary">{systemInfo.app_version}</span>
        </p>
        <p>
          <span className="text-text-faint">{t('systemInfo.pythonVersionLabel')}: </span>
          <span className="text-text-primary">{systemInfo.python_version}</span>
        </p>
        <p>
          <span className="text-text-faint">{t('systemInfo.builtAtLabel')}: </span>
          <span className="text-text-primary">
            {systemInfo.built_at
              ? new Date(systemInfo.built_at).toLocaleString(dateTimeLocaleTag())
              : t('systemInfo.builtAtDev')}
          </span>
        </p>
      </Card>

      <Card className="flex flex-col gap-2">
        <h3 className="font-medium text-text-primary">{t('systemInfo.backendLibrariesTitle')}</h3>
        <LibraryTable libraries={systemInfo.backend_libraries} />
      </Card>

      <Card className="flex flex-col gap-2">
        <h3 className="font-medium text-text-primary">{t('systemInfo.frontendLibrariesTitle')}</h3>
        <LibraryTable libraries={systemInfo.frontend_libraries} />
      </Card>

      <LogExportSection />
    </div>
  )
}
