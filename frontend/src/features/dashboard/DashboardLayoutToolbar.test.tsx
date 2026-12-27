import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { t } from '../../locales/t'
import { DashboardLayoutToolbar } from './DashboardLayoutToolbar'

describe('DashboardLayoutToolbar', () => {
  it('shows only the edit button while not editing', () => {
    render(
      <DashboardLayoutToolbar
        isEditing={false}
        onStartEditing={vi.fn()}
        onFinishEditing={vi.fn()}
        onReset={vi.fn()}
      />,
    )

    expect(screen.getByRole('button', { name: t('dashboard.layoutEditor.editButton') })).toBeDefined()
    expect(screen.queryByRole('button', { name: t('dashboard.layoutEditor.resetButton') })).toBeNull()
  })

  it('shows the done and reset buttons while editing', () => {
    render(
      <DashboardLayoutToolbar
        isEditing
        onStartEditing={vi.fn()}
        onFinishEditing={vi.fn()}
        onReset={vi.fn()}
      />,
    )

    expect(screen.getByRole('button', { name: t('dashboard.layoutEditor.doneButton') })).toBeDefined()
    expect(screen.getByRole('button', { name: t('dashboard.layoutEditor.resetButton') })).toBeDefined()
  })

  it('calls onStartEditing / onFinishEditing / onReset when clicked', () => {
    const onStartEditing = vi.fn()
    const onFinishEditing = vi.fn()
    const onReset = vi.fn()
    const { rerender } = render(
      <DashboardLayoutToolbar
        isEditing={false}
        onStartEditing={onStartEditing}
        onFinishEditing={onFinishEditing}
        onReset={onReset}
      />,
    )

    screen.getByRole('button', { name: t('dashboard.layoutEditor.editButton') }).click()
    expect(onStartEditing).toHaveBeenCalledTimes(1)

    rerender(
      <DashboardLayoutToolbar
        isEditing
        onStartEditing={onStartEditing}
        onFinishEditing={onFinishEditing}
        onReset={onReset}
      />,
    )

    screen.getByRole('button', { name: t('dashboard.layoutEditor.doneButton') }).click()
    expect(onFinishEditing).toHaveBeenCalledTimes(1)

    screen.getByRole('button', { name: t('dashboard.layoutEditor.resetButton') }).click()
    expect(onReset).toHaveBeenCalledTimes(1)
  })
})
