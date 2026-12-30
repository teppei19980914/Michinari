import { describe, expect, it, vi } from 'vitest'
import { fireEvent, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route, Routes } from 'react-router-dom'
import { PublishGanttPage } from './PublishGanttPage'
import { renderWithProviders } from '../../test/renderWithProviders'
import { ganttDetailFixture } from '../../test/fixtures'
import * as viewApi from '../../api/view'
import * as todayApi from '../../api/today'

vi.mock('../../api/view')
vi.mock('../../api/today')

function renderGanttPage() {
  return renderWithProviders(
    <Routes>
      <Route path="/gantt/:snapshotId" element={<PublishGanttPage />} />
    </Routes>,
    { initialEntries: ['/gantt/1'] },
  )
}

function renderGanttPageWithoutParam() {
  return renderWithProviders(
    <Routes>
      <Route path="/gantt-no-param" element={<PublishGanttPage />} />
    </Routes>,
    { initialEntries: ['/gantt-no-param'] },
  )
}

describe('PublishGanttPage', () => {
  it('スナップショット取得失敗時はエラー表示を出し、再試行で再取得する', async () => {
    vi.mocked(viewApi.getGanttSnapshot).mockRejectedValue(new Error('fail'))
    vi.mocked(todayApi.getToday).mockResolvedValue({ logical_date: '2026-01-05' })
    renderGanttPage()
    expect(await screen.findByRole('alert')).not.toBe(null)
    const callsBefore = vi.mocked(viewApi.getGanttSnapshot).mock.calls.length
    await userEvent.click(screen.getByRole('button', { name: '再試行' }))
    expect(vi.mocked(viewApi.getGanttSnapshot).mock.calls.length).toBeGreaterThan(callsBefore)
  })

  it('今日の取得失敗時はエラー表示を出し、再試行で再取得する', async () => {
    vi.mocked(viewApi.getGanttSnapshot).mockResolvedValue(ganttDetailFixture())
    vi.mocked(todayApi.getToday).mockRejectedValue(new Error('fail'))
    renderGanttPage()
    expect(await screen.findByRole('alert')).not.toBe(null)
    const callsBefore = vi.mocked(todayApi.getToday).mock.calls.length
    await userEvent.click(screen.getByRole('button', { name: '再試行' }))
    expect(vi.mocked(todayApi.getToday).mock.calls.length).toBeGreaterThan(callsBefore)
  })

  it('読み込み中はローディングを表示する', () => {
    vi.mocked(viewApi.getGanttSnapshot).mockReturnValue(new Promise(() => {}))
    vi.mocked(todayApi.getToday).mockReturnValue(new Promise(() => {}))
    renderGanttPage()
    expect(screen.getByRole('status')).not.toBe(null)
  })

  it('項目が無い場合は空の案内を表示する', async () => {
    vi.mocked(viewApi.getGanttSnapshot).mockResolvedValue(ganttDetailFixture({ items: [] }))
    vi.mocked(todayApi.getToday).mockResolvedValue({ logical_date: '2026-01-05' })
    renderGanttPage()
    expect(await screen.findByText('項目がありません')).not.toBe(null)
  })

  it('URLにsnapshotIdが無い場合も空文字で取得を試みる（防御的分岐）', async () => {
    vi.mocked(viewApi.getGanttSnapshot).mockRejectedValue(new Error('fail'))
    vi.mocked(todayApi.getToday).mockResolvedValue({ logical_date: '2026-01-05' })
    renderGanttPageWithoutParam()
    expect(await screen.findByRole('alert')).not.toBe(null)
    expect(viewApi.getGanttSnapshot).toHaveBeenCalledWith('')
  })

  it('項目があればタイトル・凡例・項目名を表示する', async () => {
    vi.mocked(viewApi.getGanttSnapshot).mockResolvedValue(
      ganttDetailFixture({ goal_name: '資格A', holidays: ['2026-01-04'] }),
    )
    vi.mocked(todayApi.getToday).mockResolvedValue({ logical_date: '2026-01-05' })
    renderGanttPage()
    expect(await screen.findByText('資格A')).not.toBe(null)
    expect(screen.getByText('第1章')).not.toBe(null)
    expect(screen.getByText('予定')).not.toBe(null)
    expect(screen.getByText('実績')).not.toBe(null)
    expect(screen.getByText('本日')).not.toBe(null)
    expect(screen.getByText('遅れ')).not.toBe(null)
    await waitFor(() => expect(screen.getByTestId('planned-band')).not.toBe(null))
  })

  it('「表でも確認する」を有効にすると表形式パネルが表示される（D-10）', async () => {
    vi.mocked(viewApi.getGanttSnapshot).mockResolvedValue(
      ganttDetailFixture({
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
          {
            local_item_id: 2,
            title: '第2章',
            description: null,
            planned_start_date: '2026-01-11',
            planned_end_date: '2026-01-20',
            status: 'NOT_STARTED',
            actual_start_date: null,
            actual_end_date: null,
            display_order: 1,
          },
        ],
      }),
    )
    vi.mocked(todayApi.getToday).mockResolvedValue({ logical_date: '2026-01-05' })
    renderGanttPage()

    expect(await screen.findByText('第1章')).not.toBe(null)
    expect(screen.queryByRole('table')).toBe(null)

    await userEvent.click(screen.getByRole('checkbox', { name: '表でも確認する' }))

    const table = screen.getByRole('table')
    expect(table).not.toBe(null)
    expect(screen.getByText('進行中')).not.toBe(null)
    expect(screen.getByText('2026-01-10')).not.toBe(null)
  })

  it('行（ラベル列・ガント帯のどちらか）にマウスオーバーするとその行の背景を変える（利用者指摘：マウスオーバー中の行が視覚的に分かりづらい）', async () => {
    vi.mocked(viewApi.getGanttSnapshot).mockResolvedValue(
      ganttDetailFixture({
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
          {
            local_item_id: 2,
            title: '第2章',
            description: null,
            planned_start_date: '2026-01-11',
            planned_end_date: '2026-01-20',
            status: 'NOT_STARTED',
            actual_start_date: null,
            actual_end_date: null,
            display_order: 1,
          },
        ],
      }),
    )
    vi.mocked(todayApi.getToday).mockResolvedValue({ logical_date: '2026-01-05' })
    renderGanttPage()

    const label1 = await screen.findByText('第1章')
    const label2 = screen.getByText('第2章')
    await waitFor(() => expect(screen.getAllByTestId('planned-band')).toHaveLength(2))
    const row1 = screen.getAllByTestId('planned-band')[0].parentElement as HTMLElement
    const row2 = screen.getAllByTestId('planned-band')[1].parentElement as HTMLElement

    // ラベル列をマウスオーバーすると、同じ行のガント帯も強調される
    await userEvent.hover(label1)
    expect(label1.className).toContain('bg-surface-muted')
    expect(row1.className).toContain('bg-surface-muted')
    expect(label2.className).not.toContain('bg-surface-muted')
    expect(row2.className).not.toContain('bg-surface-muted')

    await userEvent.unhover(label1)
    expect(label1.className).not.toContain('bg-surface-muted')
    expect(row1.className).not.toContain('bg-surface-muted')

    // ガント帯をマウスオーバーすると、同じ行のラベルも強調される
    await userEvent.hover(row2)
    expect(row2.className).toContain('bg-surface-muted')
    expect(label2.className).toContain('bg-surface-muted')
    expect(row1.className).not.toContain('bg-surface-muted')
    expect(label1.className).not.toContain('bg-surface-muted')

    await userEvent.unhover(row2)
    expect(row2.className).not.toContain('bg-surface-muted')
    expect(label2.className).not.toContain('bg-surface-muted')
  })

  it('日付見出し（年月・日）を表示する（利用者指摘：期間が視覚的に分からない）', async () => {
    vi.mocked(viewApi.getGanttSnapshot).mockResolvedValue(ganttDetailFixture())
    vi.mocked(todayApi.getToday).mockResolvedValue({ logical_date: '2026-01-05' })
    renderGanttPage()
    expect(await screen.findByText('資格A')).not.toBe(null)
    expect(screen.getByText('2026年1月')).not.toBe(null)
    expect(screen.getByText('1')).not.toBe(null)
    expect(screen.getByText('10')).not.toBe(null)
  })

  it('項目名が長い場合はラベル列の幅が項目名に合わせて広がる（利用者指摘：見切れる）', async () => {
    const longTitle = 'フェーズ1：受験資格の獲得＆学習計画の確定（とても長い項目名）'
    vi.mocked(viewApi.getGanttSnapshot).mockResolvedValue(
      ganttDetailFixture({ items: [{ ...ganttDetailFixture().items[0], title: longTitle }] }),
    )
    vi.mocked(todayApi.getToday).mockResolvedValue({ logical_date: '2026-01-05' })
    renderGanttPage()

    const label = await screen.findByText(longTitle)
    const columnWidth = label.parentElement?.style.width ?? ''
    const widthRem = Number(columnWidth.replace('rem', ''))
    expect(widthRem).toBeGreaterThan(8)
  })

  it('ラベル列にマウスオーバーすると作業内容・状況・予定期間を含むツールチップが見える', async () => {
    vi.mocked(viewApi.getGanttSnapshot).mockResolvedValue(
      ganttDetailFixture({
        items: [
          {
            ...ganttDetailFixture().items[0],
            description: '過去問を解く',
          },
        ],
      }),
    )
    vi.mocked(todayApi.getToday).mockResolvedValue({ logical_date: '2026-01-05' })
    renderGanttPage()

    const label = await screen.findByText('第1章')
    expect(label.title).toContain('過去問を解く')
    expect(label.title).toContain('2026-01-01')
    expect(label.title).toContain('進行中')
  })

  it('ズームスライダーを操作すると1日あたりの幅が変わる（D-12）', async () => {
    vi.mocked(viewApi.getGanttSnapshot).mockResolvedValue(ganttDetailFixture())
    vi.mocked(todayApi.getToday).mockResolvedValue({ logical_date: '2026-01-05' })
    renderGanttPage()

    const slider = (await screen.findByLabelText('表示の拡大・縮小')) as HTMLInputElement
    await waitFor(() => expect(screen.getByTestId('planned-band')).not.toBe(null))
    const widthBefore = (screen.getByTestId('planned-band') as HTMLElement).style.width

    fireEvent.change(slider, { target: { value: '2' } })

    await waitFor(() =>
      expect((screen.getByTestId('planned-band') as HTMLElement).style.width).not.toBe(widthBefore),
    )
  })
})
