import { t } from '../locales/t'

export function LoadingState() {
  return (
    <p role="status" className="text-text-secondary">
      {t('common.loading')}
    </p>
  )
}
