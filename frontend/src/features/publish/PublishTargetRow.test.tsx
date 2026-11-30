import { describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { t } from '../../locales/t'
import { renderWithProviders } from '../../test/renderWithProviders'
import { makePublishTarget } from '../../test/fixtures'
import { PublishTargetRow } from './PublishTargetRow'

describe('PublishTargetRow', () => {
  it('calls onToggle with the checkbox state', async () => {
    const user = userEvent.setup()
    const onToggle = vi.fn()
    renderWithProviders(
      <PublishTargetRow
        target={makePublishTarget()}
        checked={false}
        onToggle={onToggle}
        onStop={() => {}}
        isStopping={false}
      />,
    )

    await user.click(screen.getByRole('checkbox'))

    expect(onToggle).toHaveBeenCalledWith(true)
  })

  it('shows the work-goal warning only for work goals', () => {
    renderWithProviders(
      <PublishTargetRow
        target={makePublishTarget({ is_work_goal: true })}
        checked={false}
        onToggle={() => {}}
        onStop={() => {}}
        isStopping={false}
      />,
    )

    expect(screen.getByText(t('publish.targets.workGoalWarning'))).toBeTruthy()
  })

  it('shows a stop button only when currently published, and calls onStop', async () => {
    const user = userEvent.setup()
    const onStop = vi.fn()
    renderWithProviders(
      <PublishTargetRow
        target={makePublishTarget({ is_published: true })}
        checked={false}
        onToggle={() => {}}
        onStop={onStop}
        isStopping={false}
      />,
    )

    const stopButton = screen.getByRole('button', { name: t('publish.targets.stopButton') })
    await user.click(stopButton)
    expect(onStop).toHaveBeenCalled()
  })

  it('does not show a stop button when never published', () => {
    renderWithProviders(
      <PublishTargetRow
        target={makePublishTarget({ is_published: false })}
        checked={false}
        onToggle={() => {}}
        onStop={() => {}}
        isStopping={false}
      />,
    )

    expect(screen.queryByRole('button', { name: t('publish.targets.stopButton') })).toBeNull()
  })

  it('disables the stop button while stopping', () => {
    renderWithProviders(
      <PublishTargetRow
        target={makePublishTarget({ is_published: true })}
        checked={false}
        onToggle={() => {}}
        onStop={() => {}}
        isStopping={true}
      />,
    )

    const stopButton = screen.getByRole('button', {
      name: t('publish.targets.stopButton'),
    }) as HTMLButtonElement
    expect(stopButton.disabled).toBe(true)
  })

  it('shows the last published datetime when present', () => {
    renderWithProviders(
      <PublishTargetRow
        target={makePublishTarget({ is_published: true, last_published_at: '2026-01-01T09:00:00' })}
        checked={false}
        onToggle={() => {}}
        onStop={() => {}}
        isStopping={false}
      />,
    )

    expect(screen.getByText(/最終公開日時/)).toBeTruthy()
  })
})
