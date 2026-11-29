/** 画面遷移パス（CODING_RULES.md「置き場所ルール」）。React Router用パターンと、
 * リンク生成用関数を分けて管理する（frontend/src/constants/routes.tsと同じ構成方針）。 */
export const ROUTE_PATTERNS = {
  login: '/login',
  list: '/',
  gantt: '/gantt/:snapshotId',
  vocabDeck: '/vocab/:deckId',
  vocabQuiz: '/vocab/:deckId/quiz',
} as const

export const ROUTES = {
  login: () => ROUTE_PATTERNS.login,
  list: () => ROUTE_PATTERNS.list,
  gantt: (snapshotId: number | string) => `/gantt/${snapshotId}`,
  vocabDeck: (deckId: number | string) => `/vocab/${deckId}`,
  vocabQuiz: (deckId: number | string) => `/vocab/${deckId}/quiz`,
}
