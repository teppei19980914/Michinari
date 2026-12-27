import { describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen } from '@testing-library/react'
import { DashboardCardSlot } from './DashboardCardSlot'
import type { DashboardLayoutCard } from './dashboardCardRegistry'

function noop() {
  return undefined
}

function renderSlot(card: DashboardLayoutCard, isEditing: boolean) {
  return render(
    <DashboardCardSlot
      card={card}
      label="テストカード"
      isEditing={isEditing}
      isFirst={false}
      isLast={false}
      onMoveUp={noop}
      onMoveDown={noop}
      onToggleHidden={noop}
      onChangeSpan={noop}
      onDragStart={noop}
      onDrop={noop}
    >
      <p>カードの中身</p>
    </DashboardCardSlot>,
  )
}

describe('DashboardCardSlot', () => {
  it('renders the content directly when not editing, without the frame controls', () => {
    renderSlot({ id: 'stats', span: 1, hidden: false }, false)

    expect(screen.getByText('カードの中身')).toBeTruthy()
    expect(screen.queryByText('テストカード')).toBeNull()
  })

  it('wraps the content in the editor frame when editing', () => {
    renderSlot({ id: 'stats', span: 1, hidden: false }, true)

    expect(screen.getByText('カードの中身')).toBeTruthy()
    expect(screen.getByText('テストカード')).toBeTruthy()
  })

  it('applies the span class matching the card width', () => {
    const { container } = renderSlot({ id: 'stats', span: 2, hidden: false }, false)

    expect(container.firstElementChild?.className).toContain('lg:col-span-2')
  })

  it('falls back to a 1-column span class for an out-of-range width', () => {
    const { container } = renderSlot({ id: 'stats', span: 99 as 1 | 2 | 3, hidden: false }, false)

    expect(container.firstElementChild?.className).toContain('lg:col-span-1')
  })

  it('calls the move/hide/span handlers wired from the frame', () => {
    const onMoveUp = vi.fn()
    render(
      <DashboardCardSlot
        card={{ id: 'stats', span: 1, hidden: false }}
        label="テストカード"
        isEditing
        isFirst={false}
        isLast={false}
        onMoveUp={onMoveUp}
        onMoveDown={noop}
        onToggleHidden={noop}
        onChangeSpan={noop}
        onDragStart={noop}
        onDrop={noop}
      >
        <p>カードの中身</p>
      </DashboardCardSlot>,
    )

    screen.getByRole('button', { name: /テストカード.*上/ }).click()
    expect(onMoveUp).toHaveBeenCalled()
  })

  it('does not error when the frame reports a drag-over (span-adjusting handler is a no-op)', () => {
    renderSlot({ id: 'stats', span: 1, hidden: false }, true)
    const container = screen.getByText('カードの中身').closest('[draggable="true"]') as HTMLElement

    expect(() => fireEvent.dragOver(container)).not.toThrow()
  })
})
