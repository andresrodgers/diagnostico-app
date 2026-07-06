import { clsx } from 'clsx'

interface MetricCardProps {
  label: string
  value: string | number
  unit?: string
  severity?: 'ok' | 'warning' | 'error' | 'neutral'
  icon?: React.ReactNode
  subtitle?: string
}

const SEVERITY_CLASSES = {
  ok:      'text-[#2AA040]',
  warning: 'text-[#D97706]',
  error:   'text-[#DC2626]',
  neutral: 'text-[#0D3B5E]',
}

export function MetricCard({ label, value, unit, severity = 'neutral', icon, subtitle }: MetricCardProps) {
  return (
    <div className="flex flex-col gap-1 rounded-xl border border-[#E4E7EC] bg-white p-5 shadow-[0_1px_2px_0_rgba(16,24,40,0.05)]">
      <div className="flex items-center justify-between">
        <p className="text-xs font-semibold uppercase tracking-wider text-[#64748B]">{label}</p>
        {icon && (
          <span className={clsx('flex h-9 w-9 items-center justify-center rounded-lg bg-current/10', SEVERITY_CLASSES[severity])}>
            {icon}
          </span>
        )}
      </div>
      <p className={clsx('font-heading text-3xl font-medium leading-none', SEVERITY_CLASSES[severity])}>
        {value}
        {unit && <span className="text-base font-normal text-[#64748B] ml-1">{unit}</span>}
      </p>
      {subtitle && <p className="text-xs text-[#64748B]">{subtitle}</p>}
    </div>
  )
}
