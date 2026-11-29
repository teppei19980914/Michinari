import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { LoadingState } from './LoadingState'

describe('LoadingState', () => {
  it('読み込み中の文言をrole=statusで描画する', () => {
    render(<LoadingState />)
    expect(screen.getByRole('status').textContent).toContain('読み込み中')
  })
})
