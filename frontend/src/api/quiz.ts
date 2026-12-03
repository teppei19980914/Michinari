import { apiClient } from './client'
import type { components } from '../types/api.d.ts'

export type QuizQuestion = components['schemas']['QuizQuestionRead']
export type QuizAnswerResult = components['schemas']['QuizAnswerResultRead']
export type QuizGenerateResult = components['schemas']['QuizGenerateResultRead']

/** 今日出題すべき復習クイズ（間隔が来たもの、1日の上限まで）。今日の復習は資格試験目標に
 * 限り、選択中の目標の問題のみを返す（仕様変更2026-12-03）。 */
export function getTodayQuiz(goalId: number): Promise<QuizQuestion[]> {
  return apiClient.get<QuizQuestion[]>(`/goals/${goalId}/quiz/today`)
}

/** 選択した選択肢で解答を送信し、正誤・解説・出典・次回出題予定日を返す。 */
export function answerQuiz(questionId: number, choiceIndex: number): Promise<QuizAnswerResult> {
  return apiClient.post<QuizAnswerResult>(`/quiz/${questionId}/answer`, {
    choice_index: choiceIndex,
  })
}

/** テーマのクイズを作る・作り直す（未出題分のみ削除してから生成するため、既存の解答済み分は残る）。 */
export function generateThemeQuiz(themeId: number): Promise<QuizGenerateResult> {
  return apiClient.post<QuizGenerateResult>(`/themes/${themeId}/quiz/generate`)
}
