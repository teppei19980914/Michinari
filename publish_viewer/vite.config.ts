// test セクションを型付きで書くため、defineConfig は 'vite' ではなく 'vitest/config' から
// 取り込む（frontend/vite.config.ts と同じ理由）。
import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import basicSsl from '@vitejs/plugin-basic-ssl'

// https://vite.dev/config/
export default defineConfig({
  // basicSsl()はdevサーバ（`vite`/`npm run dev`）でのみ要る。vitestはプロセスに
  // `process.env.VITEST`を必ず設定するため、これでdevサーバ以外では無効化する。
  plugins: [react(), tailwindcss(), ...(process.env.VITEST ? [] : [basicSsl()])],
  resolve: {
    // `schedule-gantt-shared`（npm workspaces経由）とこのパッケージで異なるReactの実体が
    // 解決されると、フック呼び出しが「2つ目のReact」のdispatcherを見てnullになり
    // `useState`等が例外を投げる（単位6のデグレ確認で発覚。frontend/vite.config.tsと
    // 同じ対策）。
    dedupe: ['react', 'react-dom'],
  },
  server: {
    // publish_serverのセッションCookieはSecure属性付き（D-18）のため、ブラウザは
    // HTTPS接続上でのみ受理する。開発サーバをHTTPS化（`basicSsl()`プラグインが自己署名
    // 証明書を自動生成しserver.httpsを設定する。初回アクセス時にブラウザの警告を承認する）し、
    // /api は平文のpublish_server（開発既定ポート8200）へサーバサイドでプロキシする
    // （ブラウザからはHTTPSの単一オリジンに見える）。
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8200',
        changeOrigin: true,
      },
    },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    coverage: {
      provider: 'v8',
      reporter: ['text', 'json-summary'],
      // 判断基準はfrontend/vite.config.ts・OPERATIONS.md「フロントエンドのテストとカバレッジ」
      // と同じ（本プロジェクトでの重複記述は避ける）。
      include: ['src/**/*.ts'],
      exclude: [
        'src/**/*.test.ts',
        'src/**/*.test.tsx',
        'src/test/**',
        'src/types/**',
        'src/api/!(client).ts',
        'src/**/use*.ts',
      ],
      thresholds: {
        lines: 100,
        branches: 100,
        functions: 100,
        statements: 100,
      },
    },
  },
})
