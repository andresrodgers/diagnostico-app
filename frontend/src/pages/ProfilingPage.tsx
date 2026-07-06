import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { AlertCircle, ChevronLeft, ChevronRight, CircleHelp } from 'lucide-react'
import { getAnalysisCatalog, profileSession } from '@/api/client'
import { ColumnProfileTable } from '@/components/ColumnProfileTable'
import type { ColumnAnalysisConfig } from '@/api/types'
import { useDiagnosticoStore } from '@/store/diagnosticoStore'

export function ProfilingPage() {
  const navigate = useNavigate()
  const {
    sessionId,
    selectedSheet,
    columns,
    analysisCatalog,
    setColumns,
    setColumnConfigs,
    setAnalysisCatalog,
    columnConfigs,
  } = useDiagnosticoStore()

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [openHelp, setOpenHelp] = useState<string | null>(null)

  useEffect(() => {
    if (!sessionId) {
      navigate('/upload')
      return
    }

    const load = async () => {
      setLoading(true)
      try {
        if (analysisCatalog.length === 0) {
          const { data: catalog } = await getAnalysisCatalog()
          setAnalysisCatalog(catalog)
        }
        if (columns.length === 0) {
          const { data } = await profileSession(sessionId, selectedSheet ?? '')
          setColumns(data.columns, data.total_rows)
        }
      } catch (e: any) {
        setError(e.response?.data?.detail ?? 'Error al cargar el perfilado')
      } finally {
        setLoading(false)
      }
    }

    void load()
  }, [sessionId, selectedSheet])

  const handleChange = useCallback((configs: ColumnAnalysisConfig[]) => {
    setColumnConfigs(configs)
  }, [setColumnConfigs])

  const handleContinue = () => {
    useDiagnosticoStore.getState().goToStep('configure')
    navigate('/configure')
  }

  const selectedCount = columnConfigs.filter((config) => config.selected_analyses.some((item) => item.enabled)).length

  return (
    <div className="space-y-5">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-xl font-medium tracking-tight text-[#101828]">Seleccion por columna</h1>
          <p className="mt-0.5 text-sm text-[#6B7C93]">
            En cada fila puedes abrir el selector y activar uno o varios analisis para esa columna.
          </p>
        </div>
        <div className="flex shrink-0 gap-3">
          <button onClick={() => { useDiagnosticoStore.getState().goToStep('upload'); navigate('/upload') }} className="inline-flex h-9 items-center justify-center gap-1.5 rounded-md border border-[#D0D5DD] bg-white px-4 text-sm font-medium text-[#1A1A2E] hover:bg-[#F0F2F5]">
            <ChevronLeft size={16} /> Atras
          </button>
          <button onClick={handleContinue} disabled={selectedCount === 0} className="inline-flex h-9 items-center justify-center gap-2 rounded-md bg-[#0D3B5E] px-4 text-sm font-medium text-white hover:bg-[#0D3B5E]/90 disabled:cursor-not-allowed disabled:opacity-50">
            Configurar analisis <ChevronRight size={16} />
          </button>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-[#DC2626]/20 bg-[#DC2626]/5 px-4 py-3 text-[#DC2626]">
          <AlertCircle size={16} />
          <p className="text-sm">{error}</p>
        </div>
      )}

      {loading ? (
        <div className="flex flex-col items-center gap-4 py-20">
          <div className="h-10 w-10 animate-spin rounded-full border-4 border-[#4A9CC7] border-t-transparent" />
          <p className="text-[#6B7C93]">Cargando catalogo de analisis y perfilado...</p>
        </div>
      ) : (
        <>
          {analysisCatalog.length > 0 && (
            <div className="rounded-xl border border-[#E4E7EC] bg-white p-4 shadow-[0_1px_2px_0_rgba(16,24,40,0.05)]">
              <h3 className="text-sm font-semibold text-[#1A1A2E]">Que hace cada analisis</h3>
              <div className="mt-4 flex flex-wrap gap-2.5">
                {analysisCatalog.map((analysis) => (
                  <div key={analysis.id} className="relative inline-flex items-center gap-1.5 rounded-full border border-[#D0D5DD] bg-[#FCFCFD] px-3 py-1.5 text-xs text-[#344054]">
                    <span className="font-medium text-[#0D3B5E]">{analysis.label}</span>
                    <button
                      type="button"
                      onMouseEnter={() => setOpenHelp(analysis.id)}
                      onMouseLeave={() => setOpenHelp((current) => current === analysis.id ? null : current)}
                      onClick={() => setOpenHelp((current) => current === analysis.id ? null : analysis.id)}
                      className="text-[#98A2B3] transition-colors hover:text-[#0D3B5E]"
                    >
                      <CircleHelp size={14} />
                    </button>
                    {openHelp === analysis.id && (
                      <div
                        className="absolute left-0 top-[calc(100%+8px)] z-20 w-[320px] rounded-xl border border-[#D0D5DD] bg-white p-3 shadow-[0_12px_24px_rgba(16,24,40,0.14)]"
                        onMouseEnter={() => setOpenHelp(analysis.id)}
                        onMouseLeave={() => setOpenHelp((current) => current === analysis.id ? null : current)}
                      >
                        <div className="text-sm font-semibold text-[#0D3B5E]">{analysis.label}</div>
                        <div className="mt-1 text-xs leading-relaxed text-[#667085]">{analysis.description}</div>
                        <div className="mt-2 text-[10px] uppercase tracking-wide text-[#98A2B3]">Categoria: {analysis.category.replaceAll('_', ' ')}</div>
                        {analysis.required_params.length > 0 && (
                          <div className="mt-2 text-[11px] text-[#667085]">
                            Requiere configuracion adicional antes de ejecutar.
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {columns.length > 0 && (
            <p className="text-sm text-[#6B7C93]">
              <span className="font-semibold text-[#0D3B5E]">{selectedCount}</span> columnas con al menos un analisis activo
            </p>
          )}

          <ColumnProfileTable columns={columns} catalog={analysisCatalog} onChange={handleChange} />
        </>
      )}
    </div>
  )
}
