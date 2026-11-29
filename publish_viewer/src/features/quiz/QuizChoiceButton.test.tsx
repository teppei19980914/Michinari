import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QuizChoiceButton } from './QuizChoiceButton'

describe('QuizChoiceButton', () => {
  it('クリックするとonClickが呼ばれる', async () => {
    const onClick = vi.fn()
    render(
      <QuizChoiceButton
        label="りんご"
        disabled={false}
        isSelected={false}
        isCorrectChoice={false}
        onClick={onClick}
      />,
    )
    await userEvent.click(screen.getByRole('button', { name: 'りんご' }))
    expect(onClick).toHaveBeenCalledTimes(1)
  })

  it('disabledのとき操作できない', () => {
    render(
      <QuizChoiceButton
        label="りんご"
        disabled={true}
        isSelected={false}
        isCorrectChoice={false}
        onClick={vi.fn()}
      />,
    )
    expect((screen.getByRole('button', { name: 'りんご' }) as HTMLButtonElement).disabled).toBe(true)
  })

  it('正解の選択肢は強調表示のクラスを持つ', () => {
    render(
      <QuizChoiceButton
        label="りんご"
        disabled={true}
        isSelected={false}
        isCorrectChoice={true}
        onClick={vi.fn()}
      />,
    )
    expect(screen.getByRole('button', { name: 'りんご' }).className).toContain('border-success')
  })

  it('不正解で選んだ選択肢は警告色のクラスを持つ', () => {
    render(
      <QuizChoiceButton
        label="バナナ"
        disabled={true}
        isSelected={true}
        isCorrectChoice={false}
        onClick={vi.fn()}
      />,
    )
    expect(screen.getByRole('button', { name: 'バナナ' }).className).toContain('border-danger-text')
  })
})
