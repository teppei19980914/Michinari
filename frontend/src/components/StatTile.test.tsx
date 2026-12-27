import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { StatTile } from './StatTile'

describe('StatTile', () => {
  it('renders the label and value', () => {
    render(<StatTile label="連続報告日数" value="7日" />)

    expect(screen.getByText('連続報告日数')).toBeTruthy()
    expect(screen.getByText('7日')).toBeTruthy()
  })

  it('renders the optional children below the value', () => {
    render(
      <StatTile label="報告率" value="80%">
        <p>補足</p>
      </StatTile>,
    )

    expect(screen.getByText('補足')).toBeTruthy()
  })

  it('renders nothing extra when children are omitted', () => {
    const { container } = render(<StatTile label="報告率" value="80%" />)

    expect(container.querySelectorAll('div > *').length).toBe(2)
  })
})
