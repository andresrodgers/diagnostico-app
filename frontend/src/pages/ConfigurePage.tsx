import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { AlertCircle, ChevronLeft, Play } from 'lucide-react'
import { getResults, pollStatus, startAnalysis } from '@/api/client'
import type { AnalysisCatalogItem, ColumnAnalysisConfig, DocumentContext } from '@/api/types'
import { useDiagnosticoStore } from '@/store/diagnosticoStore'

function selectedAnalyses(configs: ColumnAnalysisConfig[], catalog: AnalysisCatalogItem[]) {
  const selected = [] as Array<{ column: string; analysis: AnalysisCatalogItem }>
  const byId = Object.fromEntries(catalog.map((item) => [item.id, item]))
  configs.forEach((config) => {
    config.selected_analyses.filter((item) => item.enabled).forEach((item) => {
      const analysis = byId[item.analysis_id]
      if (analysis) selected.push({ column: config.col_name, analysis })
    })
  })
  return selected
}

function applyDefaultParams(configs: ColumnAnalysisConfig[], catalog: AnalysisCatalogItem[]) {
  const byId = Object.fromEntries(catalog.map((item) => [item.id, item]))
  return configs.map((config) => ({
    ...config,
    selected_analyses: config.selected_analyses.map((item) => {
      const analysis = byId[item.analysis_id]
      if (!analysis) return item
      const nextParams = { ...item.params }
      analysis.required_params.forEach((param) => {
        const currentValue = nextParams[param.key]
        if ((currentValue === undefined || currentValue === null || currentValue === '') && param.default !== undefined && param.default !== null && param.default !== '') {
          nextParams[param.key] = param.default
        }
      })
      return { ...item, params: nextParams }
    }),
  }))
}

export function ConfigurePage() {
  const navigate = useNavigate()
  const {
    sessionId,
    columnConfigs,
    columns,
    analysisCatalog,
    documentContext,
    updateDocumentContext,
    setColumnConfigs,
    setJob,
    setJobProgress,
    setResults,
    goToStep,
  } = useDiagnosticoStore()

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const normalizedColumnConfigs = useMemo(
    () => applyDefaultParams(columnConfigs, analysisCatalog),
    [columnConfigs, analysisCatalog]
  )

  const activeSelections = useMemo(() => selectedAnalyses(normalizedColumnConfigs, analysisCatalog), [normalizedColumnConfigs, analysisCatalog])
  const configurableSelections = useMemo(
    () => activeSelections.filter(({ analysis }) => analysis.required_params.length > 0),
    [activeSelections]
  )

  const updateDocumentField = (key: keyof DocumentContext, value: string) => {
    updateDocumentContext({ [key]: value })
  }

  const updateAnalysisParam = (columnName: string, analysisId: string, key: string, value: string | number) => {
    const next = columnConfigs.map((config) => {
      if (config.col_name !== columnName) return config
      return {
        ...config,
        selected_analyses: config.selected_analyses.map((item) =>
          item.analysis_id === analysisId
            ? { ...item, params: { ...item.params, [key]: value } }
            : item
        ),
      }
    })
    setColumnConfigs(next)
  }

  const validate = (): string | null => {
    for (const selection of configurableSelections) {
      const config = normalizedColumnConfigs.find((item) => item.col_name === selection.column)
      const state = config?.selected_analyses.find((item) => item.analysis_id === selection.analysis.id)
      for (const param of selection.analysis.required_params) {
        const value = state?.params?.[param.key]
        if (param.required && (value === undefined || value === null || value === '')) {
          return `${selection.analysis.label} en ${selection.column} requiere completar ${param.label}.`
        }
      }
    }
    return null
  }

  const handleStart = async () => {
    if (!sessionId) return
    const validationError = validate()
    if (validationError) {
      setError(validationError)
      return
    }

    setError(null)
    setLoading(true)

    try {
      const { data: { job_id } } = await startAnalysis({
        session_id: sessionId,
        column_configs: normalizedColumnConfigs,
        document_context: documentContext,
      })
      setColumnConfigs(normalizedColumnConfigs)
      setJob(job_id)
      goToStep('dashboard')
      navigate('/dashboard')

      const poll = setInterval(async () => {
        try {
          const { data: status } = await pollStatus(job_id)
          setJobProgress(status.progress, status.status === 'done' ? 'done' : status.status === 'error' ? 'error' : 'running', status.error ?? undefined)
          if (status.status === 'done') {
            clearInterval(poll)
            const { data: results } = await getResults(sessionId)
            setResults(results)
          } else if (status.status === 'error') {
            clearInterval(poll)
            setError(status.error ?? 'Error en el analisis')
          }
        } catch {
          clearInterval(poll)
        }
      }, 2000)
    } catch (e: any) {
      setError(e.response?.data?.detail ?? 'Error al iniciar el analisis')
      setLoading(false)
    }
  }

  return (
    <div className="max-w-6xl space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-xl font-medium tracking-tight text-[#101828]">Configuracion del diagnostico</h1>
          <p className="mt-0.5 text-sm text-[#6B7C93]">Aqui solo se muestran los campos del informe y los analisis que realmente requieren configuracion.</p>
        </div>
        <button onClick={() => { goToStep('profiling'); navigate('/profiling') }} className="inline-flex h-9 items-center justify-center gap-1.5 rounded-md border border-[#D0D5DD] bg-white px-4 text-sm font-medium text-[#1A1A2E] hover:bg-[#F0F2F5]">
          <ChevronLeft size={16} /> Atras
        </button>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-[#DC2626]/20 bg-[#DC2626]/5 px-4 py-3 text-[#DC2626]">
          <AlertCircle size={16} />
          <p className="text-sm">{error}</p>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-[1.35fr_0.95fr]">
        <div className="space-y-4 rounded-xl border border-[#E4E7EC] bg-white p-5 shadow-[0_1px_2px_0_rgba(16,24,40,0.05)]">
          <h3 className="text-sm font-semibold text-[#1A1A2E]">Contexto del diagnostico</h3>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <label className="space-y-1 text-sm text-[#344054]">
              <span>Cliente</span>
              <input value={documentContext.client_name} onChange={(e) => updateDocumentField('client_name', e.target.value)} className="h-10 w-full rounded-md border border-[#D0D5DD] px-3 text-sm text-[#101828] shadow-sm focus:outline-none focus:ring-2 focus:ring-[#4A9CC7]" />
            </label>
            <label className="space-y-1 text-sm text-[#344054]">
              <span>Proyecto</span>
              <input value={documentContext.project_name} onChange={(e) => updateDocumentField('project_name', e.target.value)} className="h-10 w-full rounded-md border border-[#D0D5DD] px-3 text-sm text-[#101828] shadow-sm focus:outline-none focus:ring-2 focus:ring-[#4A9CC7]" />
            </label>
            <label className="space-y-1 text-sm text-[#344054]">
              <span>ERP / origen</span>
              <input value={documentContext.source_system} onChange={(e) => updateDocumentField('source_system', e.target.value)} className="h-10 w-full rounded-md border border-[#D0D5DD] px-3 text-sm text-[#101828] shadow-sm focus:outline-none focus:ring-2 focus:ring-[#4A9CC7]" />
            </label>
            <label className="space-y-1 text-sm text-[#344054]">
              <span>Fecha de corte</span>
              <input type="date" value={documentContext.cut_off_date} onChange={(e) => updateDocumentField('cut_off_date', e.target.value)} className="h-10 w-full rounded-md border border-[#D0D5DD] px-3 text-sm text-[#101828] shadow-sm focus:outline-none focus:ring-2 focus:ring-[#4A9CC7]" />
              <p className="text-[11px] leading-snug text-[#667085]">Fecha hasta la cual fue extraida o consolidada la informacion analizada.</p>
            </label>
            <label className="space-y-1 text-sm text-[#344054] md:col-span-2">
              <span>Universo analizado</span>
              <input value={documentContext.catalog_scope} onChange={(e) => updateDocumentField('catalog_scope', e.target.value)} className="h-10 w-full rounded-md border border-[#D0D5DD] px-3 text-sm text-[#101828] shadow-sm focus:outline-none focus:ring-2 focus:ring-[#4A9CC7]" />
            </label>
            <label className="space-y-1 text-sm text-[#344054] md:col-span-2">
              <span>Observaciones de alcance</span>
              <textarea value={documentContext.scope_notes} onChange={(e) => updateDocumentField('scope_notes', e.target.value)} className="min-h-[84px] w-full rounded-md border border-[#D0D5DD] px-3 py-2 text-sm text-[#101828] shadow-sm focus:outline-none focus:ring-2 focus:ring-[#4A9CC7]" />
            </label>
          </div>
        </div>

        <div className="space-y-4 rounded-xl border border-[#E4E7EC] bg-white p-5 shadow-[0_1px_2px_0_rgba(16,24,40,0.05)]">
          <h3 className="text-sm font-semibold text-[#1A1A2E]">Resumen de ejecucion</h3>
          <div className="grid grid-cols-2 gap-3">
            <div className="rounded-lg border border-[#D0D5DD] bg-[#FCFCFD] p-3"><div className="text-[11px] uppercase tracking-wide text-[#98A2B3]">Analisis activos</div><div className="mt-1 text-lg font-semibold text-[#0D3B5E]">{activeSelections.length}</div></div>
            <div className="rounded-lg border border-[#D0D5DD] bg-[#FCFCFD] p-3"><div className="text-[11px] uppercase tracking-wide text-[#98A2B3]">Columnas</div><div className="mt-1 text-lg font-semibold text-[#0D3B5E]">{normalizedColumnConfigs.filter((config) => config.selected_analyses.some((item) => item.enabled)).length}</div></div>
            <div className="col-span-2 rounded-lg border border-[#D0D5DD] bg-[#FCFCFD] p-3"><div className="text-[11px] uppercase tracking-wide text-[#98A2B3]">Requieren configuracion</div><div className="mt-1 text-lg font-semibold text-[#0D3B5E]">{configurableSelections.length}</div></div>
          </div>
          <div className="rounded-lg border border-[#D0D5DD] bg-[#FCFCFD] p-3 text-sm text-[#344054]">Si un analisis no necesita parametros, no aparece aqui. Los valores por defecto del catalogo se aplican automaticamente aunque no modifiques el campo.</div>
        </div>
      </div>

      <div className="space-y-4 rounded-xl border border-[#E4E7EC] bg-white p-5 shadow-[0_1px_2px_0_rgba(16,24,40,0.05)]">
        <div><h3 className="text-sm font-semibold text-[#1A1A2E]">Parametros por analisis</h3><p className="mt-1 text-xs text-[#667085]">Solo se listan los analisis seleccionados que necesitan configuracion.</p></div>

        {configurableSelections.length === 0 ? (
          <div className="rounded-lg border border-[#D0D5DD] bg-[#FCFCFD] p-4 text-sm text-[#667085]">No hay analisis activos que requieran configuracion adicional.</div>
        ) : (
          <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
            {configurableSelections.map(({ column, analysis }) => (
              <div key={`${column}-${analysis.id}`} className="rounded-lg border border-[#E4E7EC] p-4">
                <div className="text-sm font-semibold text-[#0D3B5E]">{analysis.label}</div>
                <div className="mt-1 text-xs text-[#667085]">Columna: {column}</div>
                <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2">
                  {analysis.required_params.map((param) => {
                    const currentConfig = normalizedColumnConfigs.find((config) => config.col_name === column)?.selected_analyses.find((item) => item.analysis_id === analysis.id)
                    const currentValue = (currentConfig?.params?.[param.key] as string | number | undefined) ?? (param.default as string | number | undefined) ?? ''

                    if (param.type === 'select') {
                      const options = columns.map((item) => ({ label: item.name, value: item.name }))
                      return (
                        <label key={param.key} className="space-y-1 text-sm text-[#344054]">
                          <span>{param.label}</span>
                          <select value={String(currentValue)} onChange={(e) => updateAnalysisParam(column, analysis.id, param.key, e.target.value)} className="h-10 w-full rounded-md border border-[#D0D5DD] px-3 text-sm text-[#101828] shadow-sm focus:outline-none focus:ring-2 focus:ring-[#4A9CC7]">
                            <option value="">Seleccionar...</option>
                            {options.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
                          </select>
                        </label>
                      )
                    }

                    if (param.type === 'range') {
                      return (
                        <label key={param.key} className="space-y-2 text-sm text-[#344054] md:col-span-2">
                          <span>{param.label}: <strong>{currentValue}</strong></span>
                          <input type="range" min={param.min ?? 0} max={param.max ?? 100} step={param.step ?? 1} value={Number(currentValue || 0)} onChange={(e) => updateAnalysisParam(column, analysis.id, param.key, Number(e.target.value))} className="w-full accent-[#0D3B5E]" />
                        </label>
                      )
                    }

                    return (
                      <label key={param.key} className="space-y-1 text-sm text-[#344054]">
                        <span>{param.label}</span>
                        <input type={param.type === 'number' ? 'number' : 'text'} min={param.min ?? undefined} max={param.max ?? undefined} step={param.step ?? undefined} value={String(currentValue)} onChange={(e) => updateAnalysisParam(column, analysis.id, param.key, param.type === 'number' ? Number(e.target.value) : e.target.value)} className="h-10 w-full rounded-md border border-[#D0D5DD] px-3 text-sm text-[#101828] shadow-sm focus:outline-none focus:ring-2 focus:ring-[#4A9CC7]" />
                      </label>
                    )
                  })}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <button onClick={handleStart} disabled={loading || activeSelections.length === 0} className="inline-flex h-10 items-center justify-center gap-2 rounded-md bg-[#2AA040] px-5 text-sm font-semibold text-white hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"><Play size={16} /> Iniciar diagnostico</button>
    </div>
  )
}
