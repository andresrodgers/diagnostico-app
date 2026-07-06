import { useEffect, useMemo, useState } from 'react'
import { ChevronDown } from 'lucide-react'
import { clsx } from 'clsx'
import type { AnalysisCatalogItem, AnalysisStateId, ColumnAnalysisConfig, ColumnProfile } from '@/api/types'

const STATE_META: Record<AnalysisStateId, { label: string; tone: string }> = {
  recommended: { label: 'Recomendado', tone: 'bg-[#ECFDF3] text-[#027A48] border-[#ABEFC6]' },
  available: { label: 'Disponible', tone: 'bg-[#F2F4F7] text-[#344054] border-[#D0D5DD]' },
  requires_configuration: { label: 'Requiere configuracion', tone: 'bg-[#FFF7ED] text-[#B54708] border-[#F9DBAF]' },
  not_applicable: { label: 'No aplica', tone: 'bg-[#FEF3F2] text-[#B42318] border-[#FECDCA]' },
}

const DTYPE_BADGE: Record<string, { label: string; color: string }> = {
  text: { label: 'Texto', color: '#4A9CC7' },
  numeric: { label: 'Numerico', color: '#7C3AED' },
  code: { label: 'Codigo', color: '#D97706' },
  categorical: { label: 'Categorico', color: '#2AA040' },
  mixed: { label: 'Mixto', color: '#94A3B8' },
}

interface ColumnProfileTableProps {
  columns: ColumnProfile[]
  catalog: AnalysisCatalogItem[]
  onChange: (configs: ColumnAnalysisConfig[]) => void
}

export function ColumnProfileTable({ columns, catalog, onChange }: ColumnProfileTableProps) {
  const [included, setIncluded] = useState<Record<string, boolean>>({})
  const [activeAnalyses, setActiveAnalyses] = useState<Record<string, Set<string>>>({})
  const [openColumn, setOpenColumn] = useState<string | null>(null)

  useEffect(() => {
    const inc: Record<string, boolean> = {}
    const acts: Record<string, Set<string>> = {}
    columns.forEach((col) => {
      inc[col.name] = false
      acts[col.name] = new Set()
    })
    setIncluded(inc)
    setActiveAnalyses(acts)
  }, [columns])

  useEffect(() => {
    const configs: ColumnAnalysisConfig[] = columns.map((col) => ({
      col_name: col.name,
      selected_analyses: catalog.map((analysis) => ({
        analysis_id: analysis.id,
        enabled: included[col.name] ? (activeAnalyses[col.name]?.has(analysis.id) ?? false) : false,
        params: {},
      })),
    }))
    onChange(configs)
  }, [included, activeAnalyses, columns, catalog, onChange])

  const catalogById = useMemo(() => Object.fromEntries(catalog.map((item) => [item.id, item])), [catalog])

  const toggleInclude = (colName: string) => setIncluded((prev) => ({ ...prev, [colName]: !prev[colName] }))

  const toggleAnalysis = (colName: string, analysisId: string, disabled: boolean) => {
    if (disabled) return
    setActiveAnalyses((prev) => {
      const next = new Set(prev[colName] ?? [])
      if (next.has(analysisId)) next.delete(analysisId)
      else next.add(analysisId)
      return { ...prev, [colName]: next }
    })
  }

  return (
    <div className="overflow-x-auto rounded-xl border border-[#E4E7EC] bg-white shadow-[0_1px_2px_0_rgba(16,24,40,0.05)]">
      <table className="min-w-full text-sm">
        <thead>
          <tr className="border-b border-[#E4E7EC] bg-[#F9FAFB] text-xs uppercase tracking-wide text-[#475467]">
            <th className="w-8 px-4 py-3 text-left">✓</th>
            <th className="min-w-[190px] px-4 py-3 text-left">Columna</th>
            <th className="w-28 px-4 py-3 text-left">Tipo</th>
            <th className="w-24 px-4 py-3 text-center">Nulos</th>
            <th className="w-24 px-4 py-3 text-center">Unicos</th>
            <th className="w-[220px] px-4 py-3 text-left">Muestra</th>
            <th className="min-w-[360px] px-4 py-3 text-left">Analisis disponibles</th>
          </tr>
        </thead>
        <tbody>
          {columns.map((col, idx) => {
            const isIncluded = included[col.name] ?? false
            const active = activeAnalyses[col.name] ?? new Set<string>()
            const badge = DTYPE_BADGE[col.dtype_detected] ?? { label: col.dtype_detected, color: '#94A3B8' }
            const nullPct = Math.round(col.null_rate * 100)
            const stateById = Object.fromEntries(col.analysis_states.map((state) => [state.analysis_id, state]))
            const activeLabels = [...active].map((analysisId) => catalogById[analysisId]?.label ?? analysisId)

            return (
              <tr key={col.name} className={clsx('border-t border-[#E4E7EC] align-top', idx % 2 === 0 ? 'bg-white' : 'bg-[#FCFCFD]', !isIncluded && 'opacity-60')}>
                <td className="px-4 py-3">
                  <input type="checkbox" checked={isIncluded} onChange={() => toggleInclude(col.name)} className="h-4 w-4 accent-[#0D3B5E]" />
                </td>
                <td className="px-4 py-3">
                  <div className="font-medium text-[#101828]">{col.name}</div>
                  <div className="mt-1 text-[11px] text-[#667085]">long. prom: {col.avg_length.toFixed(1)}</div>
                </td>
                <td className="px-4 py-3">
                  <span className="inline-flex items-center gap-1.5 text-xs font-medium text-[#344054]">
                    <span className="h-2 w-2 rounded-full" style={{ backgroundColor: badge.color }} />
                    {badge.label}
                  </span>
                </td>
                <td className="px-4 py-3 text-center font-semibold text-[#344054]">{nullPct}%</td>
                <td className="px-4 py-3 text-center text-[#667085]">{col.unique_count.toLocaleString()}</td>
                <td className="px-4 py-3">
                  <div className="flex flex-wrap gap-1">
                    {col.sample_values.slice(0, 3).map((value, index) => (
                      <span key={index} title={value} className="max-w-[160px] truncate rounded bg-[#F2F4F7] px-1.5 py-0.5 text-[10px] text-[#475467]">
                        {value}
                      </span>
                    ))}
                  </div>
                </td>
                <td className="relative px-4 py-3">
                  <div className="space-y-2">
                    <button
                      type="button"
                      disabled={!isIncluded}
                      onClick={() => setOpenColumn((current) => current === col.name ? null : col.name)}
                      className="inline-flex h-9 items-center gap-2 rounded-md border border-[#D0D5DD] bg-white px-3 text-sm text-[#101828] shadow-sm hover:bg-[#F9FAFB] disabled:cursor-not-allowed disabled:opacity-60"
                    >
                      Seleccionar analisis
                      <ChevronDown size={16} className={clsx('transition-transform', openColumn === col.name && 'rotate-180')} />
                    </button>

                    <div className="flex flex-wrap gap-1.5">
                      {activeLabels.length > 0 ? activeLabels.map((label) => (
                        <span key={label} className="rounded-full border border-[#D0D5DD] bg-[#F8FAFC] px-2 py-0.5 text-[11px] text-[#344054]">
                          {label}
                        </span>
                      )) : <span className="text-xs text-[#667085]">Sin analisis seleccionados</span>}
                    </div>
                  </div>

                  {openColumn === col.name && (
                    <div className="absolute right-4 top-[56px] z-20 w-[440px] rounded-xl border border-[#D0D5DD] bg-white p-3 shadow-[0_12px_24px_rgba(16,24,40,0.14)]">
                      <div className="mb-2 text-xs font-semibold uppercase tracking-wide text-[#667085]">Analisis para {col.name}</div>
                      <div className="max-h-[340px] space-y-2 overflow-y-auto pr-1">
                        {catalog.map((analysis) => {
                          const state = stateById[analysis.id]
                          if (!state) return null
                          const isDisabled = !isIncluded || state.state === 'not_applicable'
                          const isActive = active.has(analysis.id)
                          const meta = STATE_META[state.state]
                          return (
                            <label key={analysis.id} className={clsx('block rounded-lg border border-[#E4E7EC] p-2.5', isDisabled ? 'bg-[#F8FAFC]' : 'bg-white')}>
                              <div className="flex items-start gap-2">
                                <input
                                  type="checkbox"
                                  checked={isActive}
                                  disabled={isDisabled}
                                  onChange={() => toggleAnalysis(col.name, analysis.id, isDisabled)}
                                  className="mt-0.5 h-4 w-4 accent-[#0D3B5E]"
                                />
                                <div className="min-w-0 flex-1">
                                  <div className="flex items-start justify-between gap-2">
                                    <div className="text-xs font-semibold text-[#0D3B5E]">{catalogById[analysis.id]?.label ?? analysis.id}</div>
                                    <div className={clsx('shrink-0 rounded-full border px-2 py-0.5 text-[10px] font-semibold', meta.tone)}>{meta.label}</div>
                                  </div>
                                  {state.reason && <div className="mt-1 text-[11px] leading-snug text-[#667085]">{state.reason}</div>}
                                </div>
                              </div>
                            </label>
                          )
                        })}
                      </div>
                    </div>
                  )}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
