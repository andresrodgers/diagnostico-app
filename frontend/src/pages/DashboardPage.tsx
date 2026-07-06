import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  CheckCircle, AlertCircle, Download, RotateCcw,
  FileText, Copy, Layers, Globe, AlignLeft, Ruler, Code2, Package,
} from 'lucide-react'
import { exportPdf } from '@/api/client'
import { useDiagnosticoStore } from '@/store/diagnosticoStore'
import { MetricCard } from '@/components/MetricCard'
import { CompletenessChart } from '@/components/charts/CompletenessChart'
import { DuplicatesChart } from '@/components/charts/DuplicatesChart'
import { DistributionChart } from '@/components/charts/DistributionChart'
import { LanguageChart } from '@/components/charts/LanguageChart'

function SectionCard({ title, icon, children }: { title: string; icon: React.ReactNode; children: React.ReactNode }) {
  return (
    <div className="overflow-hidden rounded-xl border border-[#E4E7EC] bg-white shadow-[0_1px_2px_0_rgba(16,24,40,0.05)]">
      <div className="flex items-center gap-2 border-b border-[#E4E7EC] bg-white px-5 py-4">
        <span className="text-[#4A9CC7]">{icon}</span>
        <h3 className="text-sm font-semibold text-[#1A1A2E]">{title}</h3>
      </div>
      <div className="p-5">{children}</div>
    </div>
  )
}

export function DashboardPage() {
  const navigate = useNavigate()
  const { sessionId, jobStatus, jobProgress, jobError, results, reset, fileName } = useDiagnosticoStore()

  useEffect(() => {
    if (!sessionId) navigate('/upload')
  }, [sessionId])

  const handleExportPdf = async () => {
    if (!sessionId) return
    try {
      const { data } = await exportPdf(sessionId)
      const url = URL.createObjectURL(new Blob([data], { type: 'application/pdf' }))
      const a = document.createElement('a')
      a.href = url
      a.download = `diagnostico_${(fileName ?? 'catalogo').replace(/\.(xlsx|xls)$/i, '')}.pdf`
      a.click()
      URL.revokeObjectURL(url)
    } catch {
      alert('Error al generar el PDF')
    }
  }

  const handleReset = () => {
    reset()
    navigate('/upload')
  }

  // ── KPIs derivados ─────────────────────────────────────────────────────────
  const avgCompletion = results?.completeness?.length
    ? Math.round(results.completeness.reduce((acc, r) => acc + (1 - r.null_rate), 0) / results.completeness.length * 100)
    : null

  const totalExactDups = results?.exact_duplicates?.reduce((acc, r) => acc + r.total_duplicated_rows, 0) ?? 0
  const totalFuzzyDups = results?.fuzzy_duplicates?.reduce((acc, r) => acc + r.group_count, 0) ?? 0
  const totalTokenDups = (results?.raw_metrics?.token_duplicates ?? []).reduce((acc, r) => acc + r.group_count, 0)
  const enrichmentScore = results?.enrichment?.avg_score ?? null

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-xl font-medium tracking-tight text-[#101828]">Resultados del diagnóstico</h1>
          {fileName && <p className="mt-0.5 text-sm text-[#6B7C93]">{fileName}</p>}
        </div>
        <div className="flex gap-3">
          <button
            onClick={handleReset}
            className="inline-flex h-9 items-center justify-center gap-1.5 rounded-md border border-[#D0D5DD] bg-white px-4 text-sm font-medium text-[#1A1A2E] transition-colors hover:bg-[#F0F2F5]"
          >
            <RotateCcw size={15} /> Nuevo diagnóstico
          </button>
          {results && (
            <button
              onClick={handleExportPdf}
              className="inline-flex h-9 items-center justify-center gap-2 rounded-md bg-[#0D3B5E] px-4 text-sm font-medium text-white transition-colors hover:bg-[#0D3B5E]/90"
            >
              <Download size={15} /> Exportar PDF
            </button>
          )}
        </div>
      </div>

      {/* Progress / Estado */}
      {jobStatus !== 'done' && (
        <div className="space-y-4 rounded-xl border border-[#E4E7EC] bg-white p-6 shadow-[0_1px_2px_0_rgba(16,24,40,0.05)]">
          {jobStatus === 'running' && (
            <>
              <div className="flex items-center justify-between text-sm">
                <span className="font-medium text-[#6B7C93]">Ejecutando análisis...</span>
                <span className="font-bold text-[#0D3B5E]">{Math.round(jobProgress * 100)}%</span>
              </div>
              <div className="h-2.5 w-full rounded-full bg-[#E4E7EC]">
                <div
                  className="h-2.5 rounded-full bg-[#4A9CC7] transition-all duration-500"
                  style={{ width: `${Math.round(jobProgress * 100)}%` }}
                />
              </div>
              <p className="text-xs text-[#6B7C93]">Este proceso puede tomar varios minutos dependiendo del volumen de datos</p>
            </>
          )}
          {jobStatus === 'idle' && (
            <p className="text-[#64748B] text-sm">Esperando inicio del análisis...</p>
          )}
          {jobStatus === 'error' && (
            <div className="flex items-center gap-2 text-danger">
              <AlertCircle size={16} />
              <p className="text-sm">{jobError ?? 'Error durante el análisis'}</p>
            </div>
          )}
        </div>
      )}

      {/* Resultados */}
      {results && (
        <>
          {/* KPIs */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {avgCompletion !== null && (
              <MetricCard
                label="Completitud promedio"
                value={`${avgCompletion}%`}
                severity={avgCompletion >= 90 ? 'ok' : avgCompletion >= 70 ? 'warning' : 'error'}
                icon={<CheckCircle size={18} />}
              />
            )}
            {totalExactDups > 0 && (
              <MetricCard
                label="Duplicados exactos"
                value={totalExactDups.toLocaleString()}
                unit="filas"
                severity="error"
                icon={<Copy size={18} />}
              />
            )}
            {totalFuzzyDups > 0 && (
              <MetricCard
                label="Duplicados similares"
                value={totalFuzzyDups.toLocaleString()}
                unit="grupos"
                severity="warning"
                icon={<Layers size={18} />}
              />
            )}
            {totalTokenDups > 0 && (
              <MetricCard
                label="Dups. reordenados"
                value={totalTokenDups.toLocaleString()}
                unit="grupos"
                severity="warning"
                icon={<Layers size={18} />}
              />
            )}
            {enrichmentScore !== null && (
              <MetricCard
                label="Score de enriquecimiento"
                value={`${enrichmentScore}%`}
                severity={enrichmentScore >= 75 ? 'ok' : enrichmentScore >= 50 ? 'warning' : 'error'}
                icon={<FileText size={18} />}
              />
            )}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            {/* Completitud */}
            {results.completeness.length > 0 && (
              <SectionCard title="Completitud por columna" icon={<CheckCircle size={16} />}>
                <CompletenessChart data={results.completeness} />
              </SectionCard>
            )}

            {/* Idioma */}
            {results.language.length > 0 && (
              <SectionCard title="Distribución de idioma" icon={<Globe size={16} />}>
                <div className="space-y-4">
                  {results.language.map((r) => <LanguageChart key={r.column} data={r} />)}
                </div>
              </SectionCard>
            )}

            {/* Duplicados exactos */}
            {results.exact_duplicates.length > 0 && (
              <SectionCard title="Duplicados exactos" icon={<Copy size={16} />}>
                <DuplicatesChart data={results.exact_duplicates} mode="exact" />
                {results.exact_duplicates.slice(0, 2).map((r) =>
                  r.groups.length > 0 ? (
                    <div key={r.column} className="mt-4">
                      <p className="text-xs font-semibold text-[#64748B] mb-2">Columna: {r.column}</p>
                      <div className="space-y-1 max-h-36 overflow-y-auto">
                        {r.groups.slice(0, 8).map((g) => (
                          <div key={g.group_id} className="text-xs bg-red-50 border border-red-100 rounded px-2 py-1">
                            <span className="font-medium text-danger">{g.count}×</span>{' '}
                            <span className="text-[#334155]">{g.values[0]}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : null
                )}
              </SectionCard>
            )}

            {/* Duplicados fuzzy */}
            {results.fuzzy_duplicates.length > 0 && results.fuzzy_duplicates.some((r) => r.group_count > 0) && (
              <SectionCard title="Duplicados similares (fuzzy)" icon={<Layers size={16} />}>
                {results.fuzzy_duplicates.slice(0, 2).map((r) =>
                  r.groups.length > 0 ? (
                    <div key={r.column} className="mb-4">
                      <p className="text-xs font-semibold text-[#64748B] mb-2">
                        {r.column} · {r.group_count} grupos encontrados
                      </p>
                      <div className="space-y-2 max-h-48 overflow-y-auto">
                        {r.groups.slice(0, 5).map((g) => (
                          <div key={g.group_id} className="bg-amber-50 border border-amber-100 rounded p-2">
                            <p className="text-[10px] text-warning font-semibold mb-1">
                              Grupo {g.group_id} · {g.count} filas · similitud {g.similarity}%
                            </p>
                            <div className="space-y-0.5">
                              {g.values.slice(0, 4).map((v, i) => (
                                <p key={i} className="text-xs text-[#334155] truncate">{v}</p>
                              ))}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : null
                )}
              </SectionCard>
            )}

            {/* Duplicados por reordenamiento */}
            {(results.raw_metrics?.token_duplicates ?? []).length > 0 &&
              (results.raw_metrics?.token_duplicates ?? []).some((r) => r.group_count > 0) && (
              <SectionCard title="Duplicados por reordenamiento" icon={<Layers size={16} />}>
                {(results.raw_metrics?.token_duplicates ?? []).slice(0, 2).map((r) =>
                  r.groups.length > 0 ? (
                    <div key={r.column} className="mb-4">
                      <p className="text-xs font-semibold text-[#64748B] mb-2">
                        {r.column} · {r.group_count} grupos encontrados
                      </p>
                      <div className="space-y-2 max-h-48 overflow-y-auto">
                        {r.groups.slice(0, 5).map((g) => (
                          <div key={g.group_id} className="bg-amber-50 border border-amber-100 rounded p-2">
                            <p className="text-[10px] text-warning font-semibold mb-1">
                              Grupo {g.group_id} · {g.count} filas
                            </p>
                            <div className="space-y-0.5">
                              {g.values.slice(0, 4).map((v, i) => (
                                <p key={i} className="text-xs text-[#334155] truncate">{v}</p>
                              ))}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : null
                )}
              </SectionCard>
            )}

            {/* Composición del código */}
            {(results.raw_metrics?.code_composition ?? []).length > 0 && (
              <SectionCard title="Composición del código" icon={<Code2 size={16} />}>
                {(results.raw_metrics?.code_composition ?? []).map((r) => (
                  <div key={r.column} className="mb-5 last:mb-0">
                    <p className="mb-2 text-xs font-semibold text-[#64748B]">Columna: {r.column}</p>
                    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                      <div className="rounded-lg bg-[#F8FAFC] p-3">
                        <p className="text-[10px] uppercase tracking-wide text-[#94A3B8]">Tipo</p>
                        <p className="mt-0.5 text-sm font-semibold text-[#0D3B5E] capitalize">{r.composition_type.replace(/_/g, ' ')}</p>
                      </div>
                      <div className="rounded-lg bg-[#F8FAFC] p-3">
                        <p className="text-[10px] uppercase tracking-wide text-[#94A3B8]">Unicidad</p>
                        <p className={`mt-0.5 text-sm font-semibold ${r.unique_rate >= 0.99 ? 'text-[#2AA040]' : r.unique_rate >= 0.95 ? 'text-[#D97706]' : 'text-[#DC2626]'}`}>
                          {(r.unique_rate * 100).toFixed(1)}%
                        </p>
                      </div>
                      <div className="rounded-lg bg-[#F8FAFC] p-3">
                        <p className="text-[10px] uppercase tracking-wide text-[#94A3B8]">Patrón dominante</p>
                        <p className="mt-0.5 font-mono text-xs text-[#344054]">{r.dominant_format || '—'}</p>
                      </div>
                      {r.has_separators && (
                        <div className="rounded-lg bg-[#F8FAFC] p-3">
                          <p className="text-[10px] uppercase tracking-wide text-[#94A3B8]">Separadores</p>
                          <p className="mt-0.5 font-mono text-sm text-[#344054]">{r.separator_chars.join('  ')}</p>
                        </div>
                      )}
                      {r.has_separators && (
                        <div className="rounded-lg bg-[#F8FAFC] p-3">
                          <p className="text-[10px] uppercase tracking-wide text-[#94A3B8]">Segmentos</p>
                          <p className="mt-0.5 text-sm font-semibold text-[#344054]">{r.segment_count}</p>
                        </div>
                      )}
                      {r.duplicate_count > 0 && (
                        <div className="rounded-lg bg-red-50 p-3">
                          <p className="text-[10px] uppercase tracking-wide text-[#94A3B8]">Códigos duplicados</p>
                          <p className="mt-0.5 text-sm font-semibold text-[#DC2626]">{r.duplicate_count.toLocaleString()}</p>
                        </div>
                      )}
                    </div>
                    {r.sample_values.length > 0 && (
                      <div className="mt-3 flex flex-wrap gap-1.5">
                        {r.sample_values.map((v, i) => (
                          <span key={i} className="rounded bg-[#F2F4F7] px-2 py-0.5 font-mono text-[11px] text-[#475467]">{v}</span>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </SectionCard>
            )}

            {/* Análisis de stock */}
            {(results.raw_metrics?.stock_ranking ?? []).length > 0 && (
              <SectionCard title="Análisis de stock" icon={<Package size={16} />}>
                {(results.raw_metrics?.stock_ranking ?? []).map((r) => (
                  <div key={r.column} className="mb-5 last:mb-0">
                    <p className="mb-2 text-xs font-semibold text-[#64748B]">Columna: {r.column}</p>
                    <div className="mb-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
                      <div className="rounded-lg bg-[#F8FAFC] p-3">
                        <p className="text-[10px] uppercase tracking-wide text-[#94A3B8]">Stock total</p>
                        <p className="mt-0.5 text-sm font-semibold text-[#0D3B5E]">{r.total_stock.toLocaleString()}</p>
                      </div>
                      <div className="rounded-lg bg-[#F8FAFC] p-3">
                        <p className="text-[10px] uppercase tracking-wide text-[#94A3B8]">Stock promedio</p>
                        <p className="mt-0.5 text-sm font-semibold text-[#344054]">{r.avg_stock.toLocaleString()}</p>
                      </div>
                      <div className={`rounded-lg p-3 ${r.zero_stock_pct > 30 ? 'bg-amber-50' : 'bg-[#F8FAFC]'}`}>
                        <p className="text-[10px] uppercase tracking-wide text-[#94A3B8]">Ítems sin stock</p>
                        <p className={`mt-0.5 text-sm font-semibold ${r.zero_stock_pct > 30 ? 'text-[#D97706]' : 'text-[#344054]'}`}>
                          {r.zero_stock_count.toLocaleString()} ({r.zero_stock_pct.toFixed(1)}%)
                        </p>
                      </div>
                      <div className="rounded-lg bg-[#F8FAFC] p-3">
                        <p className="text-[10px] uppercase tracking-wide text-[#94A3B8]">Ítems activos</p>
                        <p className="mt-0.5 text-sm font-semibold text-[#2AA040]">{r.nonzero_items.toLocaleString()}</p>
                      </div>
                    </div>
                    {r.top_items.length > 0 && (
                      <div className="mb-4">
                        <p className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-[#64748B]">Top ítems por stock</p>
                        <div className="overflow-x-auto">
                          <table className="min-w-full text-xs">
                            <thead>
                              <tr className="border-b border-[#E2E8F0]">
                                <th className="py-1.5 text-left text-[#94A3B8]">#</th>
                                <th className="py-1.5 text-left text-[#94A3B8]">Código</th>
                                <th className="py-1.5 px-3 text-right text-[#94A3B8]">Stock</th>
                                {r.top_items[0]?.location && <th className="py-1.5 text-left text-[#94A3B8]">Ubicación</th>}
                              </tr>
                            </thead>
                            <tbody>
                              {r.top_items.slice(0, 10).map((item, i) => (
                                <tr key={i} className="border-b border-[#F1F5F9]">
                                  <td className="py-1.5 text-[#94A3B8]">{i + 1}</td>
                                  <td className="py-1.5 font-mono font-medium text-[#0D3B5E]">{item.code}</td>
                                  <td className="py-1.5 px-3 text-right font-semibold text-[#344054]">{item.stock.toLocaleString()}</td>
                                  {item.location && <td className="py-1.5 text-[#667085]">{item.location}</td>}
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    )}
                    {r.by_location.length > 0 && (
                      <div>
                        <p className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-[#64748B]">Resumen por ubicación</p>
                        <div className="space-y-1.5 max-h-48 overflow-y-auto">
                          {r.by_location.map((loc, i) => (
                            <div key={i} className="flex items-center justify-between rounded bg-[#F8FAFC] px-3 py-1.5">
                              <span className="text-xs text-[#344054]">{loc.location}</span>
                              <div className="flex gap-4 text-[11px]">
                                <span className="text-[#0D3B5E] font-semibold">{loc.total_stock.toLocaleString()} u.</span>
                                <span className="text-[#94A3B8]">{loc.item_count} ítems</span>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </SectionCard>
            )}

            {/* Caracteres del texto */}
            {results.text_quality.length > 0 && (
              <SectionCard title="Caracteres del texto" icon={<AlignLeft size={16} />}>
                <div className="overflow-x-auto">
                  <table className="min-w-full text-xs">
                    <thead>
                      <tr className="border-b border-[#E2E8F0]">
                        <th className="py-2 text-left text-[#64748B] font-semibold">Columna</th>
                        <th className="py-2 px-3 text-center text-[#64748B] font-semibold">Min</th>
                        <th className="py-2 px-3 text-center text-[#64748B] font-semibold">Max</th>
                        <th className="py-2 px-3 text-center text-[#64748B] font-semibold">Prom</th>
                        <th className="py-2 px-3 text-center text-[#64748B] font-semibold">Todo mayús</th>
                        <th className="py-2 px-3 text-center text-[#64748B] font-semibold">Caract. esp.</th>
                      </tr>
                    </thead>
                    <tbody>
                      {results.text_quality.map((r) => (
                        <tr key={r.column} className="border-b border-[#F1F5F9]">
                          <td className="py-2 font-medium text-primary">{r.column}</td>
                          <td className="py-2 px-3 text-center text-[#64748B]">{r.min_length}</td>
                          <td className="py-2 px-3 text-center text-[#64748B]">{r.max_length}</td>
                          <td className="py-2 px-3 text-center text-[#64748B]">{r.avg_length}</td>
                          <td className="py-2 px-3 text-center">
                            <span className={r.all_caps_count > 0 ? 'text-warning font-semibold' : 'text-success'}>
                              {r.all_caps_count}
                            </span>
                          </td>
                          <td className="py-2 px-3 text-center">
                            <span className={r.special_chars_count > 0 ? 'text-warning font-semibold' : 'text-success'}>
                              {r.special_chars_count}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </SectionCard>
            )}

            {/* UOM */}
            {results.uom.length > 0 && results.uom.some((r) => r.standardizable_groups > 0) && (
              <SectionCard title="Estandarización de unidades" icon={<Ruler size={16} />}>
                {results.uom.map((r) =>
                  r.variations.length > 0 ? (
                    <div key={r.column} className="mb-4">
                      <p className="text-xs text-[#64748B] mb-2">
                        <span className="font-semibold">{r.column}</span> · {r.total_unique} valores únicos · {r.standardizable_groups} grupos con variantes
                      </p>
                      <div className="space-y-1.5">
                        {r.variations.slice(0, 6).map((v) => (
                          <div key={v.canonical} className="flex items-center gap-2 text-xs">
                            <span className="font-bold text-primary w-12">{v.canonical}</span>
                            <span className="text-[#64748B]">→</span>
                            <div className="flex flex-wrap gap-2">
                              {v.variations.map((vv) => (
                                <span key={vv} className="flex items-center gap-1 text-xs text-warning font-medium">
                                  <span className="w-1.5 h-1.5 rounded-full bg-warning flex-shrink-0" />
                                  {vv}
                                </span>
                              ))}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : null
                )}
              </SectionCard>
            )}

            {/* Distribución de valores */}
            {results.distribution.length > 0 && (
              <div className="lg:col-span-2">
                <SectionCard title="Distribución de valores" icon={<AlignLeft size={16} />}>
                  <div className="space-y-8">
                    {results.distribution.map((r) => (
                      <div key={r.column}>
                        <p className="text-xs font-semibold text-[#64748B] mb-3">{r.column}</p>
                        <DistributionChart data={r} />
                      </div>
                    ))}
                  </div>
                </SectionCard>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  )
}
