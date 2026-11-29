import { afterEach, describe, expect, it } from 'vitest'
import { getLocale, isLocale, setLocale, t } from './t'

describe('t()', () => {
  afterEach(() => {
    setLocale('ja')
  })

  it('文字列キーを解決する', () => {
    expect(t('login.heading')).toBe('ログイン')
  })

  it('未解決のキーはキー文字列自体を返す', () => {
    expect(t('no.such.key')).toBe('no.such.key')
  })

  it('{{var}}を置換する', () => {
    expect(t('quiz.progressLabel', { current: 1, total: 5 })).toBe('1 / 5')
  })

  it('日本語は単数/複数の語形変化を持たないため、常に同じ文言を返す', () => {
    expect(t('vocab.cardCount', { count: 1 })).toBe('1件')
    expect(t('vocab.cardCount', { count: 3 })).toBe('3件')
  })

  it('英語はcountを明示すると単数/複数を切り替える', () => {
    setLocale('en')
    expect(t('vocab.cardCount', { count: 1 })).toBe('1 card')
    expect(t('vocab.cardCount', { count: 3 })).toBe('3 cards')
  })

  it('countを明示しなくてもvarsが単一の数値ならそれを数量として使う', () => {
    setLocale('en')
    expect(t('vocab.cardCount', { amount: 1 })).toBe('{{count}} card')
  })

  it('varsが複数かつcountを含まない場合は単数と判定しない（other形）', () => {
    setLocale('en')
    expect(t('vocab.cardCount', { amount: 1, extra: 2 })).toBe('{{count}} cards')
  })

  it('vars省略時は{{count}}を置換せずother形のまま返す', () => {
    setLocale('en')
    expect(t('vocab.cardCount')).toBe('{{count}} cards')
  })
})

describe('setLocale/getLocale/isLocale', () => {
  afterEach(() => {
    setLocale('ja')
  })

  it('setLocaleで切り替えた値をgetLocaleが返す', () => {
    setLocale('en')
    expect(getLocale()).toBe('en')
  })

  it('isLocaleはja/enのみ真を返す', () => {
    expect(isLocale('ja')).toBe(true)
    expect(isLocale('en')).toBe(true)
    expect(isLocale('fr')).toBe(false)
  })
})
