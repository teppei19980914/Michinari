import { describe, expect, it } from 'vitest'
import { quoteCsvField, sanitizeCsvFormulaPrefix, splitHeaderRow, stripBom, UTF8_BOM } from './csv'

describe('quoteCsvField', () => {
  it('wraps the value in double quotes and escapes embedded quotes', () => {
    expect(quoteCsvField('a"b')).toBe('"a""b"')
  })
})

describe('stripBom', () => {
  it('removes a leading UTF-8 BOM', () => {
    expect(stripBom(`${UTF8_BOM}abc`)).toBe('abc')
  })

  it('returns the text unchanged when there is no BOM', () => {
    expect(stripBom('abc')).toBe('abc')
  })
})

describe('sanitizeCsvFormulaPrefix', () => {
  it('leaves an ordinary value unchanged', () => {
    expect(sanitizeCsvFormulaPrefix('ordinary')).toBe('ordinary')
  })

  it.each(['=1+1', '+1', '-1', '@SUM(A1)'])(
    'prefixes a value starting with a formula character (%s)',
    (value) => {
      expect(sanitizeCsvFormulaPrefix(value)).toBe(`'${value}`)
    },
  )

  it('prefixes a value with leading whitespace before a formula character (trim bypass)', () => {
    expect(sanitizeCsvFormulaPrefix('  =1+1')).toBe("'  =1+1")
  })

  it('prefixes a value with a leading tab before a formula character (trim bypass)', () => {
    expect(sanitizeCsvFormulaPrefix('\t=1+1')).toBe("'\t=1+1")
  })
})

describe('splitHeaderRow', () => {
  it('separates the BOM-stripped header line from the rest of the body', () => {
    expect(splitHeaderRow(`${UTF8_BOM}a,b\r\nc,d\r\n`)).toEqual({
      headerLine: 'a,b',
      body: 'c,d\r\n',
    })
  })

  it('works without a BOM', () => {
    expect(splitHeaderRow('a,b\nc,d\n')).toEqual({ headerLine: 'a,b', body: 'c,d\n' })
  })

  it('returns an empty body when the text has only a header row', () => {
    expect(splitHeaderRow(`${UTF8_BOM}a,b`)).toEqual({ headerLine: 'a,b', body: '' })
  })
})
