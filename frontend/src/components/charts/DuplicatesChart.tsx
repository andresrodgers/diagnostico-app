import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer } from 'recharts'
import type { DuplicatesResult } from '@/api/types'

interface Props {
  data: DuplicatesResult[]
  mode: 'exact' | 'fuzzy'
}

const COLORS = ['#DC2626', '#2AA040', '#D97706', '#4A9CC7', '#7C3AED']

export function DuplicatesChart({ data, mode }: Props) {
  if (data.length === 0) return null

  const total = data[0]?.total_duplicated_rows ?? 0
  const label = mode === 'exact' ? 'duplicados exactos' : 'duplicados similares'

  const pieData = data.map((d) => ({
    name: d.column.length > 20 ? d.column.slice(0, 18) + '…' : d.column,
    value: d.total_duplicated_rows,
    groups: d.group_count,
  }))

  if (pieData.every((d) => d.value === 0)) {
    return (
      <div className="flex items-center justify-center h-40 text-success font-medium text-sm">
        ✓ Sin {label} detectados
      </div>
    )
  }

  return (
    <div>
      <p className="text-sm text-[#64748B] mb-3">
        Total de filas con {label}: <span className="font-bold text-danger">{total.toLocaleString()}</span>
      </p>
      <ResponsiveContainer width="100%" height={200}>
        <PieChart>
          <Pie
            data={pieData}
            dataKey="value"
            nameKey="name"
            cx="50%"
            cy="50%"
            outerRadius={70}
            label={({ name, value }) => `${name}: ${value}`}
            labelLine={false}
          >
            {pieData.map((_, i) => (
              <Cell key={i} fill={COLORS[i % COLORS.length]} />
            ))}
          </Pie>
          <Tooltip formatter={(val, name) => [`${val} filas`, name as string]} />
        </PieChart>
      </ResponsiveContainer>
    </div>
  )
}
