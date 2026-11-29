/** 画面・部品の描画テスト用に、本番と同じProviderで包んで描画する共通ヘルパ
 * （frontend/src/test/renderWithProviders.tsxと同じ考え方）。
 *
 * `AuthProvider`（実際に`GET /auth/session`を呼ぶ）をそのまま使うと、個々の画面のテストが
 * 認証状態の確認とは無関係にネットワーク呼び出しのモックを強制されるため、`AuthContext`へ
 * 直接値を注入する（既定はログイン済み状態。未ログイン等を検証するテストは`auth`オプションで
 * 上書きする）。 */
import type { ReactElement, ReactNode } from 'react'
import { render, type RenderResult } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter, type InitialEntry } from 'react-router-dom'
import { vi } from 'vitest'
import { AuthContext, type AuthStatus } from '../features/auth/useAuth'
import { accountFixture } from './fixtures'
import type { Account } from '../api/auth'

export interface RenderAuthOverrides {
  status?: AuthStatus
  account?: Account | null
  csrfToken?: string | null
  login?: (username: string, password: string) => Promise<void>
  logout?: () => Promise<void>
  clearSession?: () => void
}

export interface RenderWithProvidersOptions {
  initialEntries?: InitialEntry[]
  auth?: RenderAuthOverrides
}

function createTestQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  })
}

export function renderWithProviders(
  ui: ReactElement,
  options: RenderWithProvidersOptions = {},
): RenderResult {
  const queryClient = createTestQueryClient()
  const authValue = {
    status: 'authenticated' as AuthStatus,
    account: accountFixture(),
    csrfToken: 'test-csrf-token',
    login: vi.fn().mockResolvedValue(undefined),
    logout: vi.fn().mockResolvedValue(undefined),
    clearSession: vi.fn(),
    ...options.auth,
  }
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={options.initialEntries ?? ['/']}>
        <AuthContext.Provider value={authValue}>{children}</AuthContext.Provider>
      </MemoryRouter>
    </QueryClientProvider>
  )

  return render(ui, { wrapper })
}
