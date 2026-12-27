import { apiClient } from './client'
import type { components } from '../types/api.d.ts'

export type ExamResultRead = components['schemas']['ExamResultRead']
export type ExamResultCreate = components['schemas']['ExamResultCreate']
export type ExamResultUpdate = components['schemas']['ExamResultUpdate']
export type RetrospectiveRead = components['schemas']['RetrospectiveRead']
export type WorkReportRead = components['schemas']['WorkReportRead']
export type MonthlyReportUpdateRequest = components['schemas']['MonthlyReportUpdateRequest']
export type WorkEvaluationReportRead = components['schemas']['WorkEvaluationReportRead']
export type WorkEvaluationReportGenerateRequest =
  components['schemas']['WorkEvaluationReportGenerateRequest']
export type WorkEvaluationReportUpdate = components['schemas']['WorkEvaluationReportUpdate']

export function registerExamResult(
  subjectId: number,
  payload: ExamResultCreate,
): Promise<ExamResultRead> {
  return apiClient.post<ExamResultRead>(`/subjects/${subjectId}/result`, payload)
}

export function updateExamResult(
  resultId: number,
  payload: ExamResultUpdate,
): Promise<ExamResultRead> {
  return apiClient.patch<ExamResultRead>(`/results/${resultId}`, payload)
}

export function getRetrospective(
  goalId: number,
  anonymized = false,
): Promise<RetrospectiveRead | null> {
  return apiClient.get<RetrospectiveRead | null>(
    `/goals/${goalId}/retrospective?anonymized=${anonymized}`,
  )
}

export function generateRetrospective(
  goalId: number,
  anonymize: boolean,
): Promise<RetrospectiveRead> {
  return apiClient.post<RetrospectiveRead>(`/goals/${goalId}/retrospective`, { anonymize })
}

// --- 月次報告（category=WORKの場合のみ、実装フェーズ分割計画書Phase22） ---

export function getMonthlyReport(goalId: number, period?: string): Promise<WorkReportRead | null> {
  const query = period ? `?period=${encodeURIComponent(period)}` : ''
  return apiClient.get<WorkReportRead | null>(`/goals/${goalId}/monthly-report${query}`)
}

export function generateMonthlyReport(
  goalId: number,
  period?: string,
  anonymize = false,
): Promise<WorkReportRead> {
  return apiClient.post<WorkReportRead>(`/goals/${goalId}/monthly-report`, { period, anonymize })
}

export function updateMonthlyReport(
  goalId: number,
  period: string,
  payload: MonthlyReportUpdateRequest,
): Promise<WorkReportRead> {
  return apiClient.patch<WorkReportRead>(
    `/goals/${goalId}/monthly-report?period=${encodeURIComponent(period)}`,
    payload,
  )
}

// --- AI評価レポート（role=EVALUATORの場合のみ、要件定義書6.11） ---

export function generateEvaluationReport(
  goalId: number,
  payload: WorkEvaluationReportGenerateRequest,
): Promise<WorkEvaluationReportRead> {
  return apiClient.post<WorkEvaluationReportRead>(
    `/goals/${goalId}/work-assignment/evaluation-reports`,
    payload,
  )
}

export function listEvaluationReports(
  goalId: number,
  memberId?: number,
): Promise<WorkEvaluationReportRead[]> {
  const query = memberId !== undefined ? `?member_id=${memberId}` : ''
  return apiClient.get<WorkEvaluationReportRead[]>(
    `/goals/${goalId}/work-assignment/evaluation-reports${query}`,
  )
}

export function updateEvaluationReport(
  goalId: number,
  reportId: number,
  payload: WorkEvaluationReportUpdate,
): Promise<WorkEvaluationReportRead> {
  return apiClient.patch<WorkEvaluationReportRead>(
    `/goals/${goalId}/work-assignment/evaluation-reports/${reportId}`,
    payload,
  )
}
