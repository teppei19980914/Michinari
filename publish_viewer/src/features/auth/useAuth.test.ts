import { describe, expect, it } from 'vitest'
import { renderHook } from '@testing-library/react'
import { useAuth } from './useAuth'

describe('useAuth', () => {
  it('AuthProviderの外で呼ぶと例外を投げる', () => {
    expect(() => renderHook(() => useAuth())).toThrow('AuthProvider')
  })
})
