import { describe, expect, it } from 'vitest'
import { screen } from '@testing-library/react'
import { t } from '../../locales/t'
import { renderWithProviders } from '../../test/renderWithProviders'
import { makePublishHistory } from '../../test/fixtures'
import { PublishHistorySection } from './PublishHistorySection'

describe('PublishHistorySection', () => {
  it('shows the empty message when there is no history', () => {
    renderWithProviders(<PublishHistorySection history={[]} />)
    expect(screen.getByText(t('publish.history.empty'))).toBeTruthy()
  })

  it('shows the reason and target for each row', () => {
    renderWithProviders(
      <PublishHistorySection
        history={[
          makePublishHistory({ goal_name: '資格A', target_label: '', reason: 'GOAL_COMPLETED' }),
          makePublishHistory({
            goal_name: '資格B',
            target_label: '英単語',
            reason: 'MANUAL_UNPUBLISH',
          }),
        ]}
      />,
    )

    expect(screen.getByText('資格A')).toBeTruthy()
    expect(screen.getByText('資格B / 英単語')).toBeTruthy()
    expect(screen.getByText(t('publish.history.reason.GOAL_COMPLETED'))).toBeTruthy()
    expect(screen.getByText(t('publish.history.reason.MANUAL_UNPUBLISH'))).toBeTruthy()
  })
})
