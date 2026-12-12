import { describe, expect, it } from 'vitest'
import { screen } from '@testing-library/react'
import { t } from '../../locales/t'
import { renderWithProviders } from '../../test/renderWithProviders'
import { makePublishTarget } from '../../test/fixtures'
import { PublishConfirmList } from './PublishConfirmList'

describe('PublishConfirmList', () => {
  it('lists every selected target by its fixed type label, and shows the goal name in the title', () => {
    renderWithProviders(
      <PublishConfirmList
        goalName="資格A"
        selected={[
          makePublishTarget({ target_type: 'GANTT', local_id: 1 }),
          makePublishTarget({ target_type: 'VOCAB', local_id: 2 }),
        ]}
      />,
    )

    expect(screen.getByText(t('publish.targets.confirmTitle', { goalName: '資格A' }))).toBeTruthy()
    expect(screen.getByText(t('publish.targets.ganttLabel'))).toBeTruthy()
    expect(screen.getByText(t('publish.targets.vocabLabel'))).toBeTruthy()
  })
})
