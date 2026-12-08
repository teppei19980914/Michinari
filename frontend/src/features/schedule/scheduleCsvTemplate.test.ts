import { describe, expect, it } from 'vitest'
import { t } from '../../locales/t'
import { UTF8_BOM } from '../../utils/csv'
import { buildScheduleCsvTemplate } from './scheduleCsvTemplate'
import { DEFAULT_COLUMN_KEYS } from './scheduleColumnLayout'

describe('buildScheduleCsvTemplate', () => {
  it('先頭にUTF-8 BOMを付ける', () => {
    expect(buildScheduleCsvTemplate().startsWith(UTF8_BOM)).toBe(true)
  })

  it('既定7列の見出しラベルをCSVの列見出しとして含む', () => {
    const template = buildScheduleCsvTemplate()
    for (const key of DEFAULT_COLUMN_KEYS) {
      expect(template).toContain(t(`schedule.columns.${key}`))
    }
  })

  it('見出し行はCRLFで終わる', () => {
    expect(buildScheduleCsvTemplate().endsWith('\r\n')).toBe(true)
  })
})
