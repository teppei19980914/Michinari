import { describe, expect, it } from 'vitest'
import { screen } from '@testing-library/react'
import { t } from '../../locales/t'
import { renderWithProviders } from '../../test/renderWithProviders'
import { makePublishTarget } from '../../test/fixtures'
import { PublishConfirmList } from './PublishConfirmList'

describe('PublishConfirmList', () => {
  it('lists every selected target by label', () => {
    renderWithProviders(
      <PublishConfirmList
        selected={[
          makePublishTarget({ target_type: 'GANTT', local_id: 1, label: '資格A' }),
          makePublishTarget({ target_type: 'VOCAB', local_id: 2, label: '英単語' }),
        ]}
      />,
    )

    expect(screen.getByText('資格A')).toBeTruthy()
    expect(screen.getByText('英単語')).toBeTruthy()
  })

  it('shows the work-goal notice when a selected target is a work goal', () => {
    renderWithProviders(
      <PublishConfirmList selected={[makePublishTarget({ is_work_goal: true })]} />,
    )

    expect(screen.getByText(t('publish.targets.confirmWorkGoalNotice'))).toBeTruthy()
  })

  it('does not show the work-goal notice when nothing selected is a work goal', () => {
    renderWithProviders(
      <PublishConfirmList selected={[makePublishTarget({ is_work_goal: false })]} />,
    )

    expect(screen.queryByText(t('publish.targets.confirmWorkGoalNotice'))).toBeNull()
  })
})
