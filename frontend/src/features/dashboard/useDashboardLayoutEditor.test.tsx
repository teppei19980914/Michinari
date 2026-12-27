import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { act, cleanup, renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { useDashboardLayoutEditor } from './useDashboardLayoutEditor'
import type { DashboardLayoutCard } from './dashboardCardRegistry'

const updateSettings = vi.hoisted(() => vi.fn())
vi.mock('../../api/settings', () => ({ updateSettings }))

function wrapper({ children }: { children: ReactNode }) {
  const queryClient = new QueryClient()
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
}

function cards(): DashboardLayoutCard[] {
  return [
    { id: 'todayMessage', span: 3, hidden: false },
    { id: 'stats', span: 1, hidden: false },
    { id: 'goalCards', span: 3, hidden: false },
  ]
}

beforeEach(() => {
  vi.clearAllMocks()
  updateSettings.mockResolvedValue({})
})

afterEach(() => {
  cleanup()
})

describe('useDashboardLayoutEditor', () => {
  it('is not editing initially and exposes the effective cards as-is', () => {
    const { result } = renderHook(() => useDashboardLayoutEditor(cards()), { wrapper })

    expect(result.current.isEditing).toBe(false)
    expect(result.current.cards).toEqual(cards())
  })

  it('seeds the draft from the effective cards on startEditing and keeps it after finishEditing', () => {
    const { result } = renderHook(() => useDashboardLayoutEditor(cards()), { wrapper })

    act(() => result.current.startEditing())
    expect(result.current.isEditing).toBe(true)
    expect(result.current.cards).toEqual(cards())

    act(() => result.current.finishEditing())
    expect(result.current.isEditing).toBe(false)
    expect(result.current.cards).toEqual(cards())
  })

  it('does not snap a saved change back to the stale server value when finishing before the refetch lands', () => {
    // PATCH /settings保存後のGET /dashboard再取得が完了する前にfinishEditingが
    // 呼ばれても、effectiveCards（propsとして渡されるサーバー側の値）がまだ古いままなら
    // それに戻らず、直前の操作結果を保ち続けることを確かめる。
    const { result, rerender } = renderHook(
      ({ effectiveCards }) => useDashboardLayoutEditor(effectiveCards),
      { wrapper, initialProps: { effectiveCards: cards() } },
    )

    act(() => result.current.startEditing())
    act(() => result.current.toggleHidden('stats', false))
    expect(result.current.cards.find((card) => card.id === 'stats')?.hidden).toBe(true)

    act(() => result.current.finishEditing())
    // サーバー側（props）はまだ古い値のまま再描画されたとする。
    rerender({ effectiveCards: cards() })

    expect(result.current.cards.find((card) => card.id === 'stats')?.hidden).toBe(true)
  })

  it('moves a card up and saves the resulting layout via PATCH /settings', async () => {
    const { result } = renderHook(() => useDashboardLayoutEditor(cards()), { wrapper })

    act(() => result.current.moveUp('stats'))

    expect(result.current.cards.map((card) => card.id)).toEqual(['stats', 'todayMessage', 'goalCards'])
    await waitFor(() =>
      expect(updateSettings).toHaveBeenCalledWith({
        dashboard_layout: { cards: result.current.cards },
      }),
    )
  })

  it('moves a card down', () => {
    const { result } = renderHook(() => useDashboardLayoutEditor(cards()), { wrapper })

    act(() => result.current.moveDown('todayMessage'))

    expect(result.current.cards.map((card) => card.id)).toEqual(['stats', 'todayMessage', 'goalCards'])
  })

  it('toggles hidden based on the current value passed in', () => {
    const { result } = renderHook(() => useDashboardLayoutEditor(cards()), { wrapper })

    act(() => result.current.toggleHidden('stats', false))

    expect(result.current.cards.find((card) => card.id === 'stats')?.hidden).toBe(true)
  })

  it('changes the span of a card', () => {
    const { result } = renderHook(() => useDashboardLayoutEditor(cards()), { wrapper })

    act(() => result.current.changeSpan('stats', 2))

    expect(result.current.cards.find((card) => card.id === 'stats')?.span).toBe(2)
  })

  it('reorders via beginDrag + dropOn', () => {
    const { result } = renderHook(() => useDashboardLayoutEditor(cards()), { wrapper })

    act(() => result.current.beginDrag('goalCards'))
    act(() => result.current.dropOn('todayMessage'))

    expect(result.current.cards.map((card) => card.id)).toEqual(['goalCards', 'todayMessage', 'stats'])
  })

  it('does nothing on dropOn when no drag was started', () => {
    const { result } = renderHook(() => useDashboardLayoutEditor(cards()), { wrapper })

    act(() => result.current.dropOn('todayMessage'))

    expect(result.current.cards).toEqual(cards())
    expect(updateSettings).not.toHaveBeenCalled()
  })

  it('resets to the registry defaults', () => {
    const { result } = renderHook(() => useDashboardLayoutEditor(cards()), { wrapper })

    act(() => result.current.resetToDefault())

    expect(result.current.cards.map((card) => card.id)).toEqual([
      'todayMessage',
      'todaySchedule',
      'stats',
      'goalCards',
      'weeklyRecap',
      'calendar',
      'quiz',
      'onThisDay',
    ])
  })
})
