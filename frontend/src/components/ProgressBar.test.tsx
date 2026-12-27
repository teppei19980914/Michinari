import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ProgressBar } from './ProgressBar'

describe('ProgressBar', () => {
  it('exposes the rounded percentage via ARIA attributes', () => {
    render(<ProgressBar ratio={0.421} label="全体進捗率 42%" />)

    const bar = screen.getByRole('progressbar', { name: '全体進捗率 42%' })
    expect(bar.getAttribute('aria-valuenow')).toBe('42')
    expect(bar.getAttribute('aria-valuemin')).toBe('0')
    expect(bar.getAttribute('aria-valuemax')).toBe('100')
  })

  it('clamps a ratio above 1 to 100%', () => {
    render(<ProgressBar ratio={1.5} label="超過" />)

    expect(screen.getByRole('progressbar').getAttribute('aria-valuenow')).toBe('100')
  })

  it('clamps a negative ratio to 0%', () => {
    render(<ProgressBar ratio={-0.2} label="未満" />)

    expect(screen.getByRole('progressbar').getAttribute('aria-valuenow')).toBe('0')
  })
})
