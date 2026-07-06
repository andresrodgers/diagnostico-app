import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import type { CompletenessResult } from '@/api/types'

interface Props { data: CompletenessResult[] }

export function CompletenessChart({ data }: Props) {
  const chartData = data.map((d) => ({
    name: d.column.length > 18 ? d.column.slice(0, 16) + '…' : d.column,
    fullName: d.column,
    pct: Math.round((d.filled / d.total) * 100),
    null_pct: Math.round(d.null_rate * 100),
  }))

  const getColor = (pct: number) => {
    if (pct >= 90) return '#2AA040'
    if (pct >= 70) return '#D97706'
    return '#DC2626'
  }

  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={chartData} margin={{ top: 10, right: 10, bottom: 50, left: 0 }}>
        <XAxis
          dataKey="name"
          tick={{ fontSize: 11, fill: '#64748B' }}
          angle={-40}
          textAnchor="end"
          interval={0}
        />
        <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 11, fill: '#64748B' }} />
        <Tooltip
          formatter={(val, _name, props) => [
            `${val}% completitud (${(props.payload as any).null_pct}% nulos)`,
            (props.payload as any).fullName,
          ]}
        />
        <Bar dataKey="pct" radius={[4, 4, 0, 0]}>
          {chartData.map((entry, i) => (
            <Cell key={i} fill={getColor(entry.pct)} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}
