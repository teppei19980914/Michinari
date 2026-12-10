import { describe, expect, it } from 'vitest'
import { parseCsvRows } from './scheduleCsvParsing'

describe('parseCsvRows', () => {
  it('カンマ区切りの複数行を分割する', () => {
    expect(parseCsvRows('a,b,c\n1,2,3\n')).toEqual([
      ['a', 'b', 'c'],
      ['1', '2', '3'],
    ])
  })

  it('先頭のUTF-8 BOMを取り除く', () => {
    expect(parseCsvRows('﻿a,b\n')).toEqual([['a', 'b']])
  })

  it('ダブルクオートで囲んだ値のカンマ・改行をフィールドの一部として扱う', () => {
    expect(parseCsvRows('"a,b","c\nd"\n1,2\n')).toEqual([
      ['a,b', 'c\nd'],
      ['1', '2'],
    ])
  })

  it('二重のダブルクオート（""）を1文字のダブルクオートとして扱う', () => {
    expect(parseCsvRows('"say ""hi""",2\n')).toEqual([['say "hi"', '2']])
  })

  it('CRLF改行にも対応する', () => {
    expect(parseCsvRows('a,b\r\n1,2\r\n')).toEqual([
      ['a', 'b'],
      ['1', '2'],
    ])
  })

  it('末尾に改行が無い最終行も取り込む', () => {
    expect(parseCsvRows('a,b\n1,2')).toEqual([
      ['a', 'b'],
      ['1', '2'],
    ])
  })

  it('空行は無視する', () => {
    expect(parseCsvRows('a,b\n\n1,2\n')).toEqual([
      ['a', 'b'],
      ['1', '2'],
    ])
  })

  it('空文字列の入力は空配列を返す', () => {
    expect(parseCsvRows('')).toEqual([])
  })
})
