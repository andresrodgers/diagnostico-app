import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import type { DistributionResult } from '@/api/types'

const COLORS = ['#0D3B5E','#4A9CC7','#2AA040','#D97706','#7C3AED','#DC2626','#059669','#B45309','#1D4ED8','#BE185D']

interface Props { data: DistributionResult }

const formatAxisLabel = (value: string) =>
  value.length > 34 ? `${value.slice(0, 32)}...` : value

export function DistributionChart({ data }: Props) {
  const chartData = [
    ...data.items.map((item: { value: string; count: number; pct: number }, i: number) => ({
      name: formatAxisLabel(item.value),
      fullName: item.value,
      count: item.count,
      pct: item.pct,
      color: COLORS[i % COLORS.length],
    })),
    ...(data.others_count > 0 ? [{
      name: `Otros (${data.total_unique - data.items.length})`,
      fullName: 'Otros valores',
      count: data.others_count,
      pct: Math.round(data.others_count / (data.items.reduce((a: number, b: { count: number }) => a + b.count, 0) + data.others_count) * 100),
      color: '#CBD5E1',
    }] : []),
  ]

  const chartHeight = Math.max(280, chartData.length * 34 + 56)

  return (
    <div>
      <p className="text-xs text-[#64748B] mb-2">{data.total_unique} valores únicos · mostrando top {data.top_n}</p>
      <ResponsiveContainer width="100%" height={chartHeight}>
        <BarChart data={chartData} layout="vertical" margin={{ left: 24, right: 40, top: 6, bottom: 12 }}>
          <XAxis type="number" tick={{ fontSize: 10, fill: '#64748B' }} />
          <YAxis
            type="category"
            dataKey="name"
            tick={{ fontSize: 11, fill: '#334155' }}
            tickLine={false}
            interval={0}
            width={245}
          />
          <Tooltip formatter={(val, _, props) => [`${val} (${(props.payload as any).pct}%)`, (props.payload as any).fullName]} />
          <Bar dataKey="count" radius={[0, 4, 4, 0]}>
            {chartData.map((entry: { color: string }, i: number) => <Cell key={i} fill={entry.color} />)}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
