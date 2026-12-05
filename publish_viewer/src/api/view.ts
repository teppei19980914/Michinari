import { apiClient } from './client'
import type { components } from '../types/api.d.ts'

export type GanttSnapshotListItem = components['schemas']['GanttSnapshotListItem']
export type GanttSnapshotDetail = components['schemas']['GanttSnapshotDetail']
export type GanttItem = components['schemas']['GanttItemIn']
export type VocabDeckListItem = components['schemas']['VocabDeckListItem']
export type VocabDeckDetail = components['schemas']['VocabDeckDetail']
export type VocabCard = components['schemas']['VocabCardIn']

export function listGanttSnapshots(): Promise<GanttSnapshotListItem[]> {
  return apiClient.get<GanttSnapshotListItem[]>('/view/goals')
}

export function getGanttSnapshot(snapshotId: number | string): Promise<GanttSnapshotDetail> {
  return apiClient.get<GanttSnapshotDetail>(`/view/gantt/${snapshotId}`)
}

export function listVocabDecks(): Promise<VocabDeckListItem[]> {
  return apiClient.get<VocabDeckListItem[]>('/view/vocab-decks')
}

export function getVocabDeck(deckId: number | string): Promise<VocabDeckDetail> {
  return apiClient.get<VocabDeckDetail>(`/view/vocab/${deckId}`)
}
