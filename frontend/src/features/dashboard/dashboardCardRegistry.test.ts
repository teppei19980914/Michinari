import { describe, expect, it } from 'vitest'
import {
  DASHBOARD_CARD_DEFAULTS,
  DASHBOARD_CARD_IDS,
  moveDashboardCardDown,
  moveDashboardCardTo,
  moveDashboardCardUp,
  reconcileDashboardLayout,
  setDashboardCardHidden,
  setDashboardCardSpan,
} from './dashboardCardRegistry'

describe('reconcileDashboardLayout', () => {
  it('keeps the saved order, span and hidden for known ids when every card is already present', () => {
    const saved = [...DASHBOARD_CARD_IDS]
      .reverse()
      .map((id) => ({ id, span: 2 as const, hidden: id === 'stats' }))

    expect(reconcileDashboardLayout(saved)).toEqual(saved)
  })

  it('appends cards missing from a saved layout, in default order, after the saved ones', () => {
    const saved = [{ id: 'goalCards', span: 3, hidden: false }]

    const result = reconcileDashboardLayout(saved)

    expect(result.map((card) => card.id)).toEqual([
      'goalCards',
      ...DASHBOARD_CARD_IDS.filter((id) => id !== 'goalCards'),
    ])
  })

  it('ignores ids no longer in the registry (a card removed in a later version)', () => {
    const saved = [
      { id: 'goalCards', span: 3, hidden: false },
      { id: 'noLongerExists', span: 1, hidden: false },
    ]

    const result = reconcileDashboardLayout(saved)

    expect(result.some((card) => card.id === 'noLongerExists')).toBe(false)
  })

  it('returns exactly the registered defaults when given an empty saved layout', () => {
    expect(reconcileDashboardLayout([])).toEqual(DASHBOARD_CARD_DEFAULTS)
  })

  it('every default card id is a known registry id (no typo between the two lists)', () => {
    expect(DASHBOARD_CARD_DEFAULTS.map((card) => card.id)).toEqual([...DASHBOARD_CARD_IDS])
  })
})

describe('moveDashboardCardUp / moveDashboardCardDown', () => {
  const cards = [
    { id: 'a', span: 1, hidden: false },
    { id: 'b', span: 1, hidden: false },
    { id: 'c', span: 1, hidden: false },
  ]

  it('swaps with the previous card', () => {
    expect(moveDashboardCardUp(cards, 'b').map((c) => c.id)).toEqual(['b', 'a', 'c'])
  })

  it('swaps with the next card', () => {
    expect(moveDashboardCardDown(cards, 'b').map((c) => c.id)).toEqual(['a', 'c', 'b'])
  })

  it('does nothing when already first/last', () => {
    expect(moveDashboardCardUp(cards, 'a').map((c) => c.id)).toEqual(['a', 'b', 'c'])
    expect(moveDashboardCardDown(cards, 'c').map((c) => c.id)).toEqual(['a', 'b', 'c'])
  })

  it('does nothing when the id is unknown', () => {
    expect(moveDashboardCardUp(cards, 'zzz').map((c) => c.id)).toEqual(['a', 'b', 'c'])
  })
})

describe('moveDashboardCardTo', () => {
  const cards = [
    { id: 'a', span: 1, hidden: false },
    { id: 'b', span: 1, hidden: false },
    { id: 'c', span: 1, hidden: false },
  ]

  it('moves the dragged card to the target position', () => {
    expect(moveDashboardCardTo(cards, 'a', 'c').map((c) => c.id)).toEqual(['b', 'c', 'a'])
  })

  it('does nothing when dragging onto itself', () => {
    expect(moveDashboardCardTo(cards, 'b', 'b').map((c) => c.id)).toEqual(['a', 'b', 'c'])
  })

  it('does nothing when either id is unknown', () => {
    expect(moveDashboardCardTo(cards, 'a', 'zzz').map((c) => c.id)).toEqual(['a', 'b', 'c'])
  })
})

describe('setDashboardCardHidden / setDashboardCardSpan', () => {
  const cards = [
    { id: 'a', span: 1, hidden: false },
    { id: 'b', span: 2, hidden: false },
  ]

  it('toggles hidden only for the matching card', () => {
    expect(setDashboardCardHidden(cards, 'a', true)).toEqual([
      { id: 'a', span: 1, hidden: true },
      { id: 'b', span: 2, hidden: false },
    ])
  })

  it('changes span only for the matching card', () => {
    expect(setDashboardCardSpan(cards, 'b', 3)).toEqual([
      { id: 'a', span: 1, hidden: false },
      { id: 'b', span: 3, hidden: false },
    ])
  })
})
