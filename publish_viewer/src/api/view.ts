import { apiClient } from './client'
import type { components } from '../types/api.d.ts'
import type { VocabCardFilterKey, VocabCardTypeKey } from '../constants/vocabQuiz'

export type GanttSnapshotListItem = components['schemas']['GanttSnapshotListItem']
export type GanttSnapshotDetail = components['schemas']['GanttSnapshotDetail']
export type GanttItem = components['schemas']['GanttItemIn']
export type VocabDeckListItem = components['schemas']['VocabDeckListItem']
export type VocabDeckDetail = components['schemas']['VocabDeckDetail']
export type VocabCard = components['schemas']['VocabCardIn']
export type VocabCardWithStats = components['schemas']['VocabCardWithStats']
export type VocabCardsWithStatsResult = components['schemas']['VocabCardsWithStatsResult']
export type VocabCardAnswerRequest = components['schemas']['VocabCardAnswerRequest']
export type VocabCardAnswerResult = components['schemas']['VocabCardAnswerResult']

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

/** 絞り込み済みのカード一覧＋正誤件数の集計を取得する（開発Todo_Web版問題集・ガント充実_v1.0
 * D-4・3.1）。`filter`/`cardType`は`vocab_card_filter_service`（publish_server）と同じキー
 * （`VOCAB_CARD_FILTER_KEYS`/`VOCAB_CARD_TYPE_KEYS`、`../constants/vocabQuiz.ts`）。 */
export function getVocabCardsWithStats(
  deckId: number | string,
  params: { filter: VocabCardFilterKey; cardType: VocabCardTypeKey },
): Promise<VocabCardsWithStatsResult> {
  const query = new URLSearchParams({ filter: params.filter, card_type: params.cardType })
  return apiClient.get<VocabCardsWithStatsResult>(`/view/vocab/${deckId}/cards-with-stats?${query}`)
}

/** 1問分の回答を記録する（CSRF必須、D-18踏襲）。応答の正誤件数をその場でカードへ反映する。 */
export function answerVocabCard(
  deckId: number | string,
  localCardId: number,
  body: VocabCardAnswerRequest,
  csrfToken: string,
): Promise<VocabCardAnswerResult> {
  return apiClient.post<VocabCardAnswerResult>(
    `/view/vocab/${deckId}/cards/${localCardId}/answer`,
    body,
    csrfToken,
  )
}
