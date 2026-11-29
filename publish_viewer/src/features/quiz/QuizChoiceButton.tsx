/** 選択肢ボタン1件（単位3）。回答後は選んだ選択肢・正解の選択肢を色で示す。 */
export function QuizChoiceButton({
  label,
  disabled,
  isSelected,
  isCorrectChoice,
  onClick,
}: {
  label: string
  disabled: boolean
  isSelected: boolean
  isCorrectChoice: boolean
  onClick: () => void
}) {
  const stateClass = isCorrectChoice
    ? 'border-success bg-accent-muted-bg'
    : isSelected
      ? 'border-danger-text'
      : 'border-border-strong'

  return (
    <button
      type="button"
      disabled={disabled}
      onClick={onClick}
      className={`rounded border px-3 py-2 text-left text-sm text-text-primary ${stateClass}`}
    >
      {label}
    </button>
  )
}
