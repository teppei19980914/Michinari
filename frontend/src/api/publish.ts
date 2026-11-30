import { apiClient } from './client'
import type { components } from '../types/api.d.ts'

export type PublishConnectionRead = components['schemas']['PublishConnectionSettingsRead']
export type PublishTargetRead = components['schemas']['PublishTargetRead']
export type PublishHistoryRead = components['schemas']['PublishHistoryRead']
export type PublishTargetType = components['schemas']['PublishTargetType']
export type PublishGoalHasTargetsRead = components['schemas']['PublishGoalHasTargetsRead']
export type PublishImportAnswersResult = components['schemas']['PublishImportAnswersResult']

export function getPublishConnection(): Promise<PublishConnectionRead> {
  return apiClient.get<PublishConnectionRead>('/publish/connection')
}

export function createPublishAccount(
  serverUrl: string,
  username: string,
  password: string,
): Promise<PublishConnectionRead> {
  return apiClient.post<PublishConnectionRead>('/publish/connection/account', {
    server_url: serverUrl,
    username,
    password,
  })
}

export function loginPublishAccount(
  serverUrl: string,
  username: string,
  password: string,
): Promise<PublishConnectionRead> {
  return apiClient.post<PublishConnectionRead>('/publish/connection/login', {
    server_url: serverUrl,
    username,
    password,
  })
}

export function disconnectPublish(): Promise<void> {
  return apiClient.delete<void>('/publish/connection')
}

export function listPublishTargets(): Promise<PublishTargetRead[]> {
  return apiClient.get<PublishTargetRead[]>('/publish/targets')
}

export function hasPublishedTargetsForGoal(goalId: number): Promise<PublishGoalHasTargetsRead> {
  return apiClient.get<PublishGoalHasTargetsRead>(`/publish/targets/for-goal/${goalId}`)
}

export function publishTargets(
  selections: { target_type: PublishTargetType; local_id: number }[],
): Promise<PublishTargetRead[]> {
  return apiClient.post<PublishTargetRead[]>('/publish/targets/publish', { selections })
}

export function unpublishTarget(
  targetType: PublishTargetType,
  localId: number,
): Promise<void> {
  return apiClient.delete<void>(`/publish/targets/${targetType}/${localId}`)
}

export function syncAllPublished(): Promise<PublishTargetRead[]> {
  return apiClient.post<PublishTargetRead[]>('/publish/sync')
}

export function listPublishHistory(): Promise<PublishHistoryRead[]> {
  return apiClient.get<PublishHistoryRead[]>('/publish/history')
}

export function importRemoteAnswers(): Promise<PublishImportAnswersResult> {
  return apiClient.post<PublishImportAnswersResult>('/publish/import-answers')
}
