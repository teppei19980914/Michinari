import { useState, type ReactNode } from 'react'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider } from './features/auth/AuthContext'
import { AuthGuard } from './features/auth/AuthGuard'
import { LoginPage } from './features/auth/LoginPage'
import { Layout } from './components/Layout'
import { PublishListPage } from './features/publishList/PublishListPage'
import { PublishGanttPage } from './features/gantt/PublishGanttPage'
import { PublishVocabDeckPage } from './features/vocab/PublishVocabDeckPage'
import { PublishQuizPage } from './features/quiz/PublishQuizPage'
import { ROUTE_PATTERNS } from './constants/routes'

function GuardedLayout({ children }: { children: ReactNode }) {
  return (
    <AuthGuard>
      <Layout>{children}</Layout>
    </AuthGuard>
  )
}

export function App() {
  const [queryClient] = useState(
    () => new QueryClient({ defaultOptions: { queries: { retry: false } } }),
  )

  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path={ROUTE_PATTERNS.login} element={<LoginPage />} />
            <Route
              path={ROUTE_PATTERNS.list}
              element={
                <GuardedLayout>
                  <PublishListPage />
                </GuardedLayout>
              }
            />
            <Route
              path={ROUTE_PATTERNS.gantt}
              element={
                <GuardedLayout>
                  <PublishGanttPage />
                </GuardedLayout>
              }
            />
            <Route
              path={ROUTE_PATTERNS.vocabDeck}
              element={
                <GuardedLayout>
                  <PublishVocabDeckPage />
                </GuardedLayout>
              }
            />
            <Route
              path={ROUTE_PATTERNS.vocabQuiz}
              element={
                <GuardedLayout>
                  <PublishQuizPage />
                </GuardedLayout>
              }
            />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  )
}
