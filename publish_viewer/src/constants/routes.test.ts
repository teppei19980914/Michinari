import { describe, expect, it } from 'vitest'
import { ROUTES } from './routes'

describe('ROUTES', () => {
  it('number/string いずれのIDでもパスを組み立てる', () => {
    expect(ROUTES.login()).toBe('/login')
    expect(ROUTES.list()).toBe('/')
    expect(ROUTES.gantt(1)).toBe('/gantt/1')
    expect(ROUTES.gantt('1')).toBe('/gantt/1')
    expect(ROUTES.vocabDeck(2)).toBe('/vocab/2')
    expect(ROUTES.vocabQuiz(2)).toBe('/vocab/2/quiz')
  })
})
