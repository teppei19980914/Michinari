import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { PublishVocabCardRow } from './PublishVocabCardRow'
import { vocabCardFixture } from '../../test/fixtures'

describe('PublishVocabCardRow', () => {
  it('TERMカードはterm/meaningを表示する', () => {
    render(<PublishVocabCardRow card={vocabCardFixture({ term: 'apple', meaning: 'りんご' })} />)
    expect(screen.getByText('apple')).not.toBe(null)
    expect(screen.getByText('りんご')).not.toBe(null)
    expect(screen.getByText('用語')).not.toBe(null)
  })

  it('SITUATIONカードはterm/situation_textを表示する', () => {
    render(
      <PublishVocabCardRow
        card={vocabCardFixture({
          card_type: 'SITUATION',
          term: '面接で聞かれたら',
          meaning: '',
          situation_text: '自己紹介をしてください',
        })}
      />,
    )
    expect(screen.getByText('面接で聞かれたら')).not.toBe(null)
    expect(screen.getByText('自己紹介をしてください')).not.toBe(null)
    expect(screen.getByText('状況')).not.toBe(null)
  })
})
