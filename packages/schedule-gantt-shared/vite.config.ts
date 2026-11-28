// frontend/vite.config.ts と同じ理由でdefineConfigは'vitest/config'から取り込む。
import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    globals: true,
    coverage: {
      provider: 'v8',
      reporter: ['text', 'json-summary'],
      // 判断基準はfrontend/vite.config.ts・OPERATIONS.md「フロントエンドのテストとカバレッジ」
      // と同じ（本パッケージでの重複記述は避ける）。index.tsは再エクスポートのみで分岐を
      // 持たないため除外、useScheduleGridGeometry.tsはフックのため閾値対象から除外する。
      exclude: ['src/**/*.test.ts', 'src/**/*.test.tsx', 'src/index.ts', 'src/**/use*.ts'],
      thresholds: {
        lines: 100,
        branches: 100,
        functions: 100,
        statements: 100,
      },
    },
  },
})
