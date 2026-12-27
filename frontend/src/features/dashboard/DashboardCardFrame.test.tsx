import { describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen } from '@testing-library/react'
import { t } from '../../locales/t'
import { DashboardCardFrame } from './DashboardCardFrame'

const CARD_LABEL = '統計サマリ'

function renderFrame(overrides: Partial<Parameters<typeof DashboardCardFrame>[0]> = {}) {
  const handlers = {
    onMoveUp: vi.fn(),
    onMoveDown: vi.fn(),
    onToggleHidden: vi.fn(),
    onChangeSpan: vi.fn(),
    onDragStart: vi.fn(),
    onDragOver: vi.fn(),
    onDrop: vi.fn(),
  }
  render(
    <DashboardCardFrame
      cardLabel={CARD_LABEL}
      span={2}
      hidden={false}
      isFirst={false}
      isLast={false}
      {...handlers}
      {...overrides}
    >
      <p>中身</p>
    </DashboardCardFrame>,
  )
  return handlers
}

describe('DashboardCardFrame', () => {
  it('shows the card label and its content', () => {
    renderFrame()

    expect(screen.getByText(CARD_LABEL)).toBeDefined()
    expect(screen.getByText('中身')).toBeDefined()
  })

  it('calls onMoveUp / onMoveDown when the move buttons are clicked', () => {
    const handlers = renderFrame()

    fireEvent.click(screen.getByLabelText(t('dashboard.layoutEditor.moveUp', { card: CARD_LABEL })))
    fireEvent.click(
      screen.getByLabelText(t('dashboard.layoutEditor.moveDown', { card: CARD_LABEL })),
    )

    expect(handlers.onMoveUp).toHaveBeenCalledTimes(1)
    expect(handlers.onMoveDown).toHaveBeenCalledTimes(1)
  })

  it('disables moving up when it is already first, and down when it is already last', () => {
    renderFrame({ isFirst: true, isLast: true })

    expect(
      (screen.getByLabelText(
        t('dashboard.layoutEditor.moveUp', { card: CARD_LABEL }),
      ) as HTMLButtonElement).disabled,
    ).toBe(true)
    expect(
      (screen.getByLabelText(
        t('dashboard.layoutEditor.moveDown', { card: CARD_LABEL }),
      ) as HTMLButtonElement).disabled,
    ).toBe(true)
  })

  it('calls onChangeSpan with the selected width', () => {
    const handlers = renderFrame()

    fireEvent.change(screen.getByDisplayValue(t('dashboard.layoutEditor.widthMedium')), {
      target: { value: '3' },
    })

    expect(handlers.onChangeSpan).toHaveBeenCalledWith(3)
  })

  it('calls onToggleHidden and shows the hidden badge once hidden', () => {
    const handlers = renderFrame()

    fireEvent.click(
      screen.getByLabelText(t('dashboard.layoutEditor.hide', { card: CARD_LABEL })),
    )
    expect(handlers.onToggleHidden).toHaveBeenCalledTimes(1)

    renderFrame({ hidden: true })
    expect(screen.getByText(t('dashboard.layoutEditor.hiddenBadge'))).toBeDefined()
  })

  it('still renders the content (dimmed) while hidden, instead of hiding it entirely', () => {
    renderFrame({ hidden: true })

    expect(screen.getByText('中身')).toBeDefined()
  })

  it('calls onDragOver on drag-over (and prevents the default to allow dropping)', () => {
    const handlers = renderFrame()
    const container = screen.getByText('中身').closest('[draggable="true"]') as HTMLElement

    const event = fireEvent.dragOver(container)

    expect(handlers.onDragOver).toHaveBeenCalledTimes(1)
    // fireEventはpreventDefault()が呼ばれるとfalseを返す。
    expect(event).toBe(false)
  })

  it('calls onDrop on drop (and prevents the default)', () => {
    const handlers = renderFrame()
    const container = screen.getByText('中身').closest('[draggable="true"]') as HTMLElement

    const event = fireEvent.drop(container)

    expect(handlers.onDrop).toHaveBeenCalledTimes(1)
    expect(event).toBe(false)
  })
})
