/** publish_serverとの通信プロトコル上の定数（CODING_RULES.md「置き場所ルール」）。
 * `publish_server/app/constants/security.py`のCSRF_HEADER_NAMEと値を一致させる契約
 * （別言語・別リポジトリ境界のため、クライアント側が独自に保持する。エンドポイントパス文字列
 * 自体も同じ理由でクライアント側に複製される前提であり、本件もその一種）。 */
export const CSRF_HEADER_NAME = 'X-CSRF-Token'
