interface Option {
  value: string
  label: string
  disabled?: boolean
}

interface Props {
  label: string
  value: string
  options: Option[]
  onChange: (value: string) => void
}

export function Select({ label, value, options, onChange }: Props) {
  return (
    <label className="flex flex-col gap-1 text-sm text-slate-300">
      {label}
      <select
        className="rounded-lg border border-slate-700 bg-slate-900 p-2 text-slate-100"
        value={value}
        onChange={(e) => onChange(e.target.value)}
      >
        <option value="">Select...</option>
        {options.map((o) => (
          <option key={o.value} value={o.value} disabled={o.disabled}>
            {o.label}
          </option>
        ))}
      </select>
    </label>
  )
}