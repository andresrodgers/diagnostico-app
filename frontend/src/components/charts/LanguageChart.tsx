import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer } from 'recharts'
import type { LanguageResult } from '@/api/types'

const LANG_COLORS: Record<string, string> = {
  'Español':    '#2AA040',
  'Inglés':     '#4A9CC7',
  'Mezcla':     '#D97706',
  'Nulo/Vacío': '#CBD5E1',
}

interface Props { data: LanguageResult }

export function LanguageChart({ data }: Props) {
  const pieData = data.distribution.map((d) => ({
    name: d.value,
    value: d.count,
    pct: d.pct,
  }))

  return (
    <div>
      <p className="text-xs text-[#64748B] mb-2">Columna: <span className="font-medium">{data.column}</span></p>
      <div className="flex items-center gap-4">
        <ResponsiveContainer width={160} height={160}>
          <PieChart>
            <Pie data={pieData} dataKey="value" cx="50%" cy="50%" outerRadius={65} innerRadius={35}>
              {pieData.map((entry, i) => (
                <Cell key={i} fill={LANG_COLORS[entry.name] ?? '#94A3B8'} />
              ))}
            </Pie>
            <Tooltip formatter={(val, name) => [`${val} registros`, name as string]} />
          </PieChart>
        </ResponsiveContainer>
        <div className="space-y-2 flex-1">
          {pieData.map((d) => (
            <div key={d.name} className="flex items-center justify-between text-sm">
              <div className="flex items-center gap-2">
                <span
                  className="w-3 h-3 rounded-sm"
                  style={{ backgroundColor: LANG_COLORS[d.name] ?? '#94A3B8' }}
                />
                <span className="text-[#334155]">{d.name}</span>
              </div>
              <span className="font-semibold text-primary">{d.pct}%</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
