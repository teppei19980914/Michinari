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
