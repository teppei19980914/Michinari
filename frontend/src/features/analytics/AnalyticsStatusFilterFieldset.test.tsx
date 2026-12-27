import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { t } from '../../locales/t'
import { AnalyticsStatusFilterFieldset } from './AnalyticsStatusFilterFieldset'
import { DEFAULT_ANALYTICS_STATUS_FILTER, type AnalyticsStatusFilter } from './selectableAnalyticsGoals'

const onToggle = vi.fn<(status: AnalyticsStatusFilter) => void>()

beforeEach(() => {
  vi.clearAllMocks()
})

afterEach(() => {
  cleanup()
})

describe('AnalyticsStatusFilterFieldset', () => {
  it('5つの状態チェックボックスを表示し、既定（ACTIVEのみ）はACTIVEだけ選択済みにする', () => {
    render(
      <AnalyticsStatusFilterFieldset
        selectedStatuses={DEFAULT_ANALYTICS_STATUS_FILTER}
        onToggle={onToggle}
      />,
    )

    expect(
      (screen.getByRole('checkbox', { name: t('analytics.statusFilter.ACTIVE') }) as HTMLInputElement)
        .checked,
    ).toBe(true)
    expect(
      (screen.getByRole('checkbox', { name: t('analytics.statusFilter.PAUSED') }) as HTMLInputElement)
        .checked,
    ).toBe(false)
    expect(
      (
        screen.getByRole('checkbox', {
          name: t('analytics.statusFilter.CLOSED_WITH_RESULT'),
        }) as HTMLInputElement
      ).checked,
    ).toBe(false)
    expect(
      (
        screen.getByRole('checkbox', {
          name: t('analytics.statusFilter.CLOSED_WITHOUT_RESULT'),
        }) as HTMLInputElement
      ).checked,
    ).toBe(false)
    expect(
      (screen.getByRole('checkbox', { name: t('analytics.statusFilter.ARCHIVED') }) as HTMLInputElement)
        .checked,
    ).toBe(false)
  })

  it('チェックボックスをクリックすると、その状態でonToggleを呼ぶ', async () => {
    render(
      <AnalyticsStatusFilterFieldset
        selectedStatuses={DEFAULT_ANALYTICS_STATUS_FILTER}
        onToggle={onToggle}
      />,
    )

    await userEvent.click(screen.getByRole('checkbox', { name: t('analytics.statusFilter.ARCHIVED') }))
    expect(onToggle).toHaveBeenCalledWith('ARCHIVED')
  })

  it('選択済みの状態を再度渡すと、そのままチェック済みで表示する（複数選択）', () => {
    render(
      <AnalyticsStatusFilterFieldset
        selectedStatuses={new Set(['ACTIVE', 'PAUSED', 'ARCHIVED'])}
        onToggle={onToggle}
      />,
    )

    expect(
      (screen.getByRole('checkbox', { name: t('analytics.statusFilter.PAUSED') }) as HTMLInputElement)
        .checked,
    ).toBe(true)
    expect(
      (screen.getByRole('checkbox', { name: t('analytics.statusFilter.ARCHIVED') }) as HTMLInputElement)
        .checked,
    ).toBe(true)
    expect(
      (
        screen.getByRole('checkbox', {
          name: t('analytics.statusFilter.CLOSED_WITH_RESULT'),
        }) as HTMLInputElement
      ).checked,
    ).toBe(false)
  })
})
