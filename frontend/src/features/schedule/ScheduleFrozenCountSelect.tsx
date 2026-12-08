function frozenCountOptions(max: number): number[] {
  return Array.from({ length: max + 1 }, (_, count) => count)
}

/** 固定する行数・固定する列数で共通の見出し付き`<select>`（`ScheduleToolbar`から分離、
 * DRYの原則・複雑度対策）。 */
export function ScheduleFrozenCountSelect({
  label,
  value,
  max,
  disabled,
  onChange,
}: {
  label: string
  value: number
  max: number
  disabled: boolean
  onChange: (count: number) => void
}) {
  return (
    <label className="flex items-center gap-1 text-xs text-text-secondary">
      {label}
      <select
        value={value}
        disabled={disabled}
        onChange={(event) => onChange(Number(event.target.value))}
        className="rounded-md border border-border-strong px-2 py-1 text-xs"
      >
        {frozenCountOptions(max).map((count) => (
          <option key={count} value={count}>
            {count}
          </option>
        ))}
      </select>
    </label>
  )
}
