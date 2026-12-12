/** 一時停止の確認（開発Todo_Web公開_v1.0 D-27改訂）。Web公開中のデータがある場合のみ、
 * 公開停止とWeb上のデータの物理削除を伴う旨の警告を重ねて表示することを固定する。 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { t } from '../../locales/t'
import { renderWithProviders } from '../../test/renderWithProviders'
import { PauseConfirmModal } from './PauseConfirmModal'

const hasPublishedTargetsForGoal = vi.hoisted(() => vi.fn())
vi.mock('../../api/publish', () => ({ hasPublishedTargetsForGoal }))

beforeEach(() => {
  vi.clearAllMocks()
  hasPublishedTargetsForGoal.mockResolvedValue({ has_published_targets: false })
})

afterEach(() => {
  cleanup()
})

describe('PauseConfirmModal', () => {
  it('confirms pausing without the publish warning when nothing is published', async () => {
    const user = userEvent.setup()
    const onConfirm = vi.fn()
    renderWithProviders(
      <PauseConfirmModal goalId={9} open onClose={() => {}} onConfirm={onConfirm} isPending={false} />,
    )

    await screen.findByText(t('goals.pause.body'))
    expect(screen.queryByText(t('goals.publishCascadeWarning'))).toBeNull()

    await user.click(screen.getByRole('button', { name: t('goals.pause.confirmButton') }))
    expect(onConfirm).toHaveBeenCalled()
  })

  it('shows the publish cascade warning when the goal has published targets', async () => {
    hasPublishedTargetsForGoal.mockResolvedValue({ has_published_targets: true })
    renderWithProviders(
      <PauseConfirmModal goalId={9} open onClose={() => {}} onConfirm={() => {}} isPending={false} />,
    )

    expect(await screen.findByText(t('goals.publishCascadeWarning'))).toBeTruthy()
  })

  it('cancels without confirming', async () => {
    const user = userEvent.setup()
    const onClose = vi.fn()
    const onConfirm = vi.fn()
    renderWithProviders(
      <PauseConfirmModal goalId={9} open onClose={onClose} onConfirm={onConfirm} isPending={false} />,
    )

    await user.click(screen.getByRole('button', { name: t('common.action.cancel') }))

    expect(onClose).toHaveBeenCalled()
    expect(onConfirm).not.toHaveBeenCalled()
  })
})
