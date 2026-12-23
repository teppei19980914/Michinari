/** 本日の作業項目表示を固定する（Phase 35、D-03で数量ベースからScheduleItem一覧ベースへ
 * 刷新）。目標ごとの見出しは、複数目標の作業項目をまとめて渡されたときだけ出す。 */
import { afterEach, describe, expect, it } from 'vitest'
import { cleanup, screen } from '@testing-library/react'
import { t } from '../../locales/t'
import { renderWithProviders } from '../../test/renderWithProviders'
import { GOAL_ID, makeTodayScheduleItem } from '../../test/fixtures'
import { TodayScheduleItemsSection } from './TodayScheduleItemsSection'

const SLOT_NAMES = ['朝の枠']

afterEach(() => {
  cleanup()
})

describe('TodayScheduleItemsSection', () => {
  it('tells the user there is nothing to do today', () => {
    renderWithProviders(
      <TodayScheduleItemsSection todayScheduleItems={[]} availableSlotNames={SLOT_NAMES} />,
    )

    expect(screen.getByText(t('dashboard.todaySchedule.empty'))).toBeDefined()
  })

  it('shows the title and the status of each item', () => {
    renderWithProviders(
      <TodayScheduleItemsSection
        todayScheduleItems={[makeTodayScheduleItem({ title: '第1章' })]}
        availableSlotNames={SLOT_NAMES}
      />,
    )

    expect(screen.getByText('第1章')).toBeDefined()
    expect(screen.getByText(t('schedule.status.NOT_STARTED'))).toBeDefined()
  })

  it('uses the theme-aware divider token so the separator is visible in dark mode too', () => {
    const { container } = renderWithProviders(
      <TodayScheduleItemsSection
        todayScheduleItems={[makeTodayScheduleItem()]}
        availableSlotNames={SLOT_NAMES}
      />,
    )

    const list = container.querySelector('ul')
    expect(list?.className).toContain('divide-border')
    expect(list?.className).not.toContain('divide-gray-100')
  })

  it('lists the usable slots only when there is any', () => {
    const { unmount } = renderWithProviders(
      <TodayScheduleItemsSection
        todayScheduleItems={[makeTodayScheduleItem()]}
        availableSlotNames={SLOT_NAMES}
      />,
    )
    expect(screen.getByText(new RegExp(t('dashboard.todaySchedule.availableSlots')))).toBeDefined()

    unmount()
    renderWithProviders(
      <TodayScheduleItemsSection
        todayScheduleItems={[makeTodayScheduleItem()]}
        availableSlotNames={[]}
      />,
    )

    expect(screen.queryByText(new RegExp(t('dashboard.todaySchedule.availableSlots')))).toBeNull()
  })

  it('heads each group with the goal name only when several goals are listed', () => {
    const { unmount } = renderWithProviders(
      <TodayScheduleItemsSection
        todayScheduleItems={[makeTodayScheduleItem()]}
        availableSlotNames={SLOT_NAMES}
      />,
    )
    // 1目標だけなら見出しは冗長なので出さない。
    expect(screen.queryByRole('heading', { name: '目標A' })).toBeNull()

    unmount()
    renderWithProviders(
      <TodayScheduleItemsSection
        todayScheduleItems={[
          makeTodayScheduleItem(),
          makeTodayScheduleItem({
            schedule_item_id: 2,
            goal_id: GOAL_ID + 1,
            goal_name: '目標B',
            title: '作業項目B',
          }),
        ]}
        availableSlotNames={SLOT_NAMES}
      />,
    )

    expect(screen.getByRole('heading', { name: '目標A' })).toBeDefined()
    expect(screen.getByRole('heading', { name: '目標B' })).toBeDefined()
  })
})
