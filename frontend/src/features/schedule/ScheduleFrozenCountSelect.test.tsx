import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ScheduleFrozenCountSelect } from './ScheduleFrozenCountSelect'

afterEach(() => {
  cleanup()
})

describe('ScheduleFrozenCountSelect', () => {
  it('0からmaxまでの選択肢を表示する', () => {
    render(
      <ScheduleFrozenCountSelect label="固定する行数" value={0} max={3} disabled={false} onChange={vi.fn()} />,
    )
    const select = screen.getByLabelText('固定する行数', { exact: false }) as HTMLSelectElement
    expect(Array.from(select.options).map((option) => option.value)).toEqual(['0', '1', '2', '3'])
  })

  it('選択を変更するとonChangeに数値で渡す', async () => {
    const onChange = vi.fn()
    render(
      <ScheduleFrozenCountSelect label="固定する行数" value={0} max={3} disabled={false} onChange={onChange} />,
    )
    await userEvent.selectOptions(screen.getByLabelText('固定する行数', { exact: false }), '2')
    expect(onChange).toHaveBeenCalledWith(2)
  })

  it('disabledのときは選択できない', () => {
    render(
      <ScheduleFrozenCountSelect label="固定する行数" value={0} max={3} disabled={true} onChange={vi.fn()} />,
    )
    expect((screen.getByLabelText('固定する行数', { exact: false }) as HTMLSelectElement).disabled).toBe(
      true,
    )
  })
})
