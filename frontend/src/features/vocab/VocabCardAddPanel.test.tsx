import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { t } from '../../locales/t'
import { renderWithProviders } from '../../test/renderWithProviders'
import { VocabCardAddPanel } from './VocabCardAddPanel'
import type { VocabCard } from '../../api/vocab'

const createVocabCard = vi.hoisted(() => vi.fn())
vi.mock('../../api/vocab', () => ({
  createVocabCard,
  updateVocabCard: vi.fn(),
  deleteVocabCard: vi.fn(),
  checkVocabCard: vi.fn(),
  getVocabCards: vi.fn(),
}))

const DECK_ID = 1

function makeCard(overrides: Partial<VocabCard> = {}): VocabCard {
  return {
    id: 1,
    deck_id: DECK_ID,
    card_type: 'TERM',
    term: '用語A',
    meaning: '意味A',
    aliases: null,
    note: null,
    situation_text: null,
    question_text: null,
    is_checked: false,
    display_order: 0,
    correct_count: 0,
    incorrect_count: 0,
    accuracy_percent: null,
    consecutive_incorrect: 0,
    last_answered_at: null,
    is_mastered: false,
    ...overrides,
  }
}

beforeEach(() => {
  vi.clearAllMocks()
  createVocabCard.mockResolvedValue(makeCard())
})

afterEach(() => {
  cleanup()
})

describe('VocabCardAddPanel', () => {
  it('shows only the add button until clicked', () => {
    renderWithProviders(<VocabCardAddPanel deckId={DECK_ID} />)

    expect(screen.getByRole('button', { name: t('vocab.deckDetail.addCardTitle') })).toBeDefined()
    expect(screen.queryByLabelText(t('vocab.deckDetail.termLabel'))).toBeNull()
  })

  it('creates a card with null aliases/note when left blank', async () => {
    const user = userEvent.setup()
    renderWithProviders(<VocabCardAddPanel deckId={DECK_ID} />)

    await user.click(screen.getByRole('button', { name: t('vocab.deckDetail.addCardTitle') }))
    await user.type(screen.getByLabelText(t('vocab.deckDetail.termLabel')), '用語B')
    await user.type(screen.getByLabelText(t('vocab.deckDetail.meaningLabel')), '意味B')
    await user.click(screen.getByRole('button', { name: t('common.action.save') }))

    await waitFor(() => expect(createVocabCard).toHaveBeenCalledOnce())
    expect(createVocabCard).toHaveBeenCalledWith(DECK_ID, {
      term: '用語B',
      meaning: '意味B',
      aliases: null,
      note: null,
      card_type: 'TERM',
    })
  })

  it('includes aliases and note when provided', async () => {
    const user = userEvent.setup()
    renderWithProviders(<VocabCardAddPanel deckId={DECK_ID} />)

    await user.click(screen.getByRole('button', { name: t('vocab.deckDetail.addCardTitle') }))
    await user.type(screen.getByLabelText(t('vocab.deckDetail.termLabel')), '用語B')
    await user.type(screen.getByLabelText(t('vocab.deckDetail.meaningLabel')), '意味B')
    await user.type(screen.getByLabelText(t('vocab.deckDetail.aliasesLabel')), '別名B')
    await user.type(screen.getByLabelText(t('vocab.deckDetail.noteLabel')), '補足B')
    await user.click(screen.getByRole('button', { name: t('common.action.save') }))

    await waitFor(() =>
      expect(createVocabCard).toHaveBeenCalledWith(DECK_ID, {
        term: '用語B',
        meaning: '意味B',
        aliases: '別名B',
        note: '補足B',
        card_type: 'TERM',
      }),
    )
  })

  it('shows situation fields and hides term/aliases fields after switching the type', async () => {
    const user = userEvent.setup()
    renderWithProviders(<VocabCardAddPanel deckId={DECK_ID} />)

    await user.click(screen.getByRole('button', { name: t('vocab.deckDetail.addCardTitle') }))
    await user.selectOptions(
      screen.getByLabelText(t('vocab.deckDetail.cardTypeLabel')),
      t('vocab.deckDetail.cardTypeOptions.SITUATION'),
    )

    expect(screen.getByLabelText(t('vocab.deckDetail.headingLabel'))).toBeTruthy()
    expect(screen.getByLabelText(t('vocab.deckDetail.situationTextLabel'))).toBeTruthy()
    expect(screen.getByLabelText(t('vocab.deckDetail.bestActionLabel'))).toBeTruthy()
    expect(screen.queryByLabelText(t('vocab.deckDetail.aliasesLabel'))).toBeNull()
  })

  it('creates a situation card with the situation fields', async () => {
    const user = userEvent.setup()
    renderWithProviders(<VocabCardAddPanel deckId={DECK_ID} />)

    await user.click(screen.getByRole('button', { name: t('vocab.deckDetail.addCardTitle') }))
    await user.selectOptions(
      screen.getByLabelText(t('vocab.deckDetail.cardTypeLabel')),
      t('vocab.deckDetail.cardTypeOptions.SITUATION'),
    )
    await user.type(screen.getByLabelText(t('vocab.deckDetail.headingLabel')), '見出しB')
    await user.type(screen.getByLabelText(t('vocab.deckDetail.situationTextLabel')), '状況B')
    await user.type(screen.getByLabelText(t('vocab.deckDetail.questionTextLabel')), '問いB')
    await user.type(screen.getByLabelText(t('vocab.deckDetail.bestActionLabel')), '最善の対応B')
    await user.type(screen.getByLabelText(t('vocab.deckDetail.explanationLabel')), '解説B')
    await user.click(screen.getByRole('button', { name: t('common.action.save') }))

    await waitFor(() =>
      expect(createVocabCard).toHaveBeenCalledWith(DECK_ID, {
        term: '見出しB',
        meaning: '最善の対応B',
        note: '解説B',
        situation_text: '状況B',
        question_text: '問いB',
        card_type: 'SITUATION',
      }),
    )
  })

  it('creates a situation card with null question/explanation when left blank', async () => {
    const user = userEvent.setup()
    renderWithProviders(<VocabCardAddPanel deckId={DECK_ID} />)

    await user.click(screen.getByRole('button', { name: t('vocab.deckDetail.addCardTitle') }))
    await user.selectOptions(
      screen.getByLabelText(t('vocab.deckDetail.cardTypeLabel')),
      t('vocab.deckDetail.cardTypeOptions.SITUATION'),
    )
    await user.type(screen.getByLabelText(t('vocab.deckDetail.headingLabel')), '見出しC')
    await user.type(screen.getByLabelText(t('vocab.deckDetail.situationTextLabel')), '状況C')
    await user.type(screen.getByLabelText(t('vocab.deckDetail.bestActionLabel')), '最善の対応C')
    await user.click(screen.getByRole('button', { name: t('common.action.save') }))

    await waitFor(() =>
      expect(createVocabCard).toHaveBeenCalledWith(DECK_ID, {
        term: '見出しC',
        meaning: '最善の対応C',
        note: null,
        situation_text: '状況C',
        question_text: null,
        card_type: 'SITUATION',
      }),
    )
  })

  it('closes the form without creating anything on cancel, and shows the button again', async () => {
    const user = userEvent.setup()
    renderWithProviders(<VocabCardAddPanel deckId={DECK_ID} />)

    await user.click(screen.getByRole('button', { name: t('vocab.deckDetail.addCardTitle') }))
    await user.click(screen.getByRole('button', { name: t('common.action.cancel') }))

    expect(createVocabCard).not.toHaveBeenCalled()
    expect(screen.getByRole('button', { name: t('vocab.deckDetail.addCardTitle') })).toBeDefined()
  })
})
