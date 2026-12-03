/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** publish_serverのAPIベースURL（ビルド時に埋め込まれる、Vite公式の環境変数の仕組み）。
   * 未設定時は相対パス（`src/api/client.ts`の既定値）のままとなり、開発時のVite proxyや、
   * publish_serverをリバースプロキシで同一オリジンに見せる配信構成では省略してよい。
   * publish_serverを別サブドメインとして配信する構成（docs/INFRASTRUCTURE.md 9〜10章）では、
   * ビルド時に設定が必須（例: `https://api.example.com`、末尾スラッシュ無し）。 */
  readonly VITE_API_BASE_URL?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
