import { useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { Upload, FileSpreadsheet, ChevronRight, AlertCircle } from 'lucide-react'
import { clsx } from 'clsx'
import { uploadExcel, selectSheet } from '@/api/client'
import { useDiagnosticoStore } from '@/store/diagnosticoStore'

export function UploadPage() {
  const navigate = useNavigate()
  const { setUploadResult, setSelectedSheet, updateSheetData, selectedSheet, sheets, sessionId, totalRows, colCount, previewRows } = useDiagnosticoStore()

  const [dragging, setDragging] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [sheetLoading, setSheetLoading] = useState(false)

  const handleFile = useCallback(async (file: File) => {
    if (!file.name.match(/\.(xlsx|xls)$/i)) {
      setError('Solo se aceptan archivos Excel (.xlsx, .xls)')
      return
    }
    setError(null)
    setLoading(true)
    try {
      const { data } = await uploadExcel(file)
      setUploadResult(data.session_id, data.sheets, file.name, data.row_count, data.col_count, data.preview_rows)
    } catch (e: any) {
      setError(e.response?.data?.detail ?? 'Error al cargar el archivo')
    } finally {
      setLoading(false)
    }
  }, [setUploadResult])

  const onDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setDragging(false)
    const file = e.dataTransfer.files[0]
    if (file) handleFile(file)
  }, [handleFile])

  const onFileInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) handleFile(file)
  }

  const handleSheetChange = async (sheet: string) => {
    if (!sessionId || sheet === selectedSheet) return
    setSheetLoading(true)
    try {
      const { data } = await selectSheet(sessionId, sheet)
      setSelectedSheet(sheet)
      updateSheetData(data.row_count, data.col_count, data.preview_rows)
    } catch {
      setError('Error al cambiar de hoja')
    } finally {
      setSheetLoading(false)
    }
  }

  const handleContinue = () => {
    navigate('/profiling')
    useDiagnosticoStore.getState().goToStep('profiling')
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-medium tracking-tight text-[#101828]">Cargar archivo</h1>
        <p className="mt-0.5 text-sm text-[#6B7C93]">Sube el catálogo Excel que deseas diagnosticar</p>
      </div>

      {/* Drop zone */}
      <div
        onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={clsx(
          'cursor-pointer rounded-xl border border-dashed bg-white p-10 text-center shadow-[0_1px_2px_0_rgba(16,24,40,0.05)] transition-colors',
          dragging ? 'border-[#4A9CC7] bg-[#4A9CC7]/5' : 'border-[#D0D5DD] hover:border-[#4A9CC7] hover:bg-[#4A9CC7]/5',
          loading && 'opacity-60 pointer-events-none'
        )}
        onClick={() => document.getElementById('file-input')?.click()}
      >
        <input id="file-input" type="file" accept=".xlsx,.xls" className="hidden" onChange={onFileInput} />
        {loading ? (
          <div className="flex flex-col items-center gap-3">
            <div className="h-9 w-9 animate-spin rounded-full border-4 border-[#4A9CC7] border-t-transparent" />
            <p className="text-[#64748B]">Procesando archivo...</p>
          </div>
        ) : (
          <div className="flex flex-col items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-[#4A9CC7]/10">
              <Upload size={22} className="text-[#4A9CC7]" />
            </div>
            <div>
              <p className="text-base font-semibold text-[#0D3B5E]">Arrastra tu archivo Excel aquí</p>
              <p className="mt-1 text-sm text-[#6B7C93]">o haz clic para seleccionarlo · .xlsx / .xls</p>
            </div>
          </div>
        )}
      </div>

      {error && (
        <div className="flex items-center gap-2 text-danger bg-red-50 border border-red-200 rounded-lg px-4 py-3">
          <AlertCircle size={16} />
          <p className="text-sm">{error}</p>
        </div>
      )}

      {/* Resultado del upload */}
      {sessionId && sheets.length > 0 && (
        <div className="overflow-hidden rounded-xl border border-[#E4E7EC] bg-white shadow-[0_1px_2px_0_rgba(16,24,40,0.05)]">
          {/* Info del archivo */}
          <div className="flex items-center justify-between border-b border-[#E4E7EC] bg-white px-5 py-4">
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#0D3B5E]/[0.08]">
                <FileSpreadsheet size={18} className="text-[#0D3B5E]" />
              </div>
              <div>
                <p className="text-sm font-semibold text-[#1A1A2E]">{useDiagnosticoStore.getState().fileName}</p>
                <p className="text-xs text-[#6B7C93]">{totalRows.toLocaleString()} filas · {colCount} columnas</p>
              </div>
            </div>
            <button
              onClick={handleContinue}
              className="inline-flex h-9 items-center justify-center gap-2 rounded-md bg-[#0D3B5E] px-4 text-sm font-medium text-white transition-colors hover:bg-[#0D3B5E]/90"
            >
              Continuar <ChevronRight size={16} />
            </button>
          </div>

          {/* Selector de hoja */}
          {sheets.length > 1 && (
            <div className="flex items-center gap-3 border-b border-[#E4E7EC] px-5 py-3">
              <span className="text-sm text-[#64748B] font-medium">Hoja a analizar:</span>
              <div className="flex gap-2">
                {sheets.map((s) => (
                  <button
                    key={s}
                    onClick={() => handleSheetChange(s)}
                    disabled={sheetLoading}
                    className={clsx(
                      'rounded-md border px-3 py-1 text-xs font-medium transition-colors',
                      selectedSheet === s
                        ? 'border-[#0D3B5E] bg-[#0D3B5E] text-white'
                        : 'border-[#D0D5DD] bg-white text-[#6B7C93] hover:border-[#0D3B5E]'
                    )}
                  >
                    {s}
                  </button>
                ))}
              </div>
              {sheetLoading && <div className="h-4 w-4 animate-spin rounded-full border-2 border-[#4A9CC7] border-t-transparent" />}
            </div>
          )}

          {/* Preview de datos */}
          {previewRows.length > 0 && (
            <div className="overflow-x-auto max-h-64">
              <table className="min-w-full text-xs">
                <thead>
                  <tr className="bg-[#F9FAFB]">
                    {Object.keys(previewRows[0]).map((col) => (
                      <th key={col} className="px-3 py-2 text-left text-[#475569] font-semibold whitespace-nowrap">
                        {col}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {previewRows.map((row, i) => (
                    <tr key={i} className={i % 2 === 0 ? 'bg-white' : 'bg-[#F8FAFC]'}>
                      {Object.values(row).map((val, j) => (
                        <td key={j} className="px-3 py-1.5 text-[#334155] whitespace-nowrap max-w-[200px] truncate" title={String(val)}>
                          {String(val)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
