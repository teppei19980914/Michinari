import type { Account } from '../api/auth'
import type {
  GanttSnapshotDetail,
  GanttSnapshotListItem,
  VocabCard,
  VocabCardWithStats,
  VocabDeckDetail,
  VocabDeckListItem,
} from '../api/view'

export function accountFixture(overrides: Partial<Account> = {}): Account {
  return { id: 1, username: 'alice', created_at: '2026-01-01T00:00:00Z', ...overrides }
}

export function ganttListItemFixture(
  overrides: Partial<GanttSnapshotListItem> = {},
): GanttSnapshotListItem {
  return {
    id: 1,
    local_goal_id: 10,
    goal_name: '資格A',
    updated_at: '2026-01-01T00:00:00Z',
    ...overrides,
  }
}

export function ganttDetailFixture(overrides: Partial<GanttSnapshotDetail> = {}): GanttSnapshotDetail {
  return {
    id: 1,
    local_goal_id: 10,
    goal_name: '資格A',
    items: [
      {
        local_item_id: 1,
        title: '第1章',
        description: null,
        planned_start_date: '2026-01-01',
        planned_end_date: '2026-01-10',
        status: 'IN_PROGRESS',
        actual_start_date: '2026-01-01',
        actual_end_date: null,
        display_order: 0,
      },
    ],
    columns: [],
    cells: [],
    holidays: ['2026-01-01'],
    updated_at: '2026-01-01T00:00:00Z',
    ...overrides,
  }
}

export function vocabListItemFixture(overrides: Partial<VocabDeckListItem> = {}): VocabDeckListItem {
  return {
    id: 1,
    local_deck_id: 20,
    deck_name: '英単語',
    card_count: 1,
    updated_at: '2026-01-01T00:00:00Z',
    ...overrides,
  }
}

export function vocabCardFixture(overrides: Partial<VocabCard> = {}): VocabCard {
  return {
    local_card_id: 1,
    card_type: 'TERM',
    term: 'apple',
    meaning: 'りんご',
    aliases: null,
    note: null,
    situation_text: null,
    question_text: null,
    display_order: 0,
    is_checked: false,
    ...overrides,
  }
}

export function vocabCardWithStatsFixture(
  overrides: Partial<VocabCardWithStats> = {},
): VocabCardWithStats {
  return {
    ...vocabCardFixture(),
    answered_count: 0,
    correct_count: 0,
    ...overrides,
  }
}

export function vocabDeckDetailFixture(overrides: Partial<VocabDeckDetail> = {}): VocabDeckDetail {
  return {
    id: 1,
    local_deck_id: 20,
    deck_name: '英単語',
    cards: [vocabCardFixture()],
    updated_at: '2026-01-01T00:00:00Z',
    ...overrides,
  }
}
