import { apiClient } from './client'
import type { components } from '../types/api.d.ts'

export type TodayResponse = components['schemas']['TodayResponse']

/** サーバの論理日（D-09）。クライアント側では論理日を判断しない（CLAUDE.md規約）。 */
export function getToday(): Promise<TodayResponse> {
  return apiClient.get<TodayResponse>('/today')
}
