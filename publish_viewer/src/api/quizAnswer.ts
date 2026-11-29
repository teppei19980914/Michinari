import { apiClient } from './client'
import type { components } from '../types/api.d.ts'

export type QuizAnswerResult = components['schemas']['QuizAnswerResult']

export function answerQuizQuestion(
  questionId: number | string,
  chosenIndex: number,
  clientAnswerUuid: string,
  csrfToken: string,
): Promise<QuizAnswerResult> {
  return apiClient.post<QuizAnswerResult>(
    `/view/quiz/${questionId}/answer`,
    { chosen_index: chosenIndex, client_answer_uuid: clientAnswerUuid },
    csrfToken,
  )
}
