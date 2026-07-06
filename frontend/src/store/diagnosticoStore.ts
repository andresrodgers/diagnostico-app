import { create } from 'zustand'
import type {
  AnalysisCatalogItem,
  ColumnAnalysisConfig,
  ColumnProfile,
  DocumentContext,
  SessionResults,
} from '@/api/types'

export type WizardStep = 'upload' | 'profiling' | 'configure' | 'dashboard'

const STEP_ORDER: WizardStep[] = ['upload', 'profiling', 'configure', 'dashboard']

const defaultDocumentContext: DocumentContext = {
  client_name: 'Cliente no especificado',
  project_name: 'Diagnostico de catalogo',
  source_system: 'Archivo Excel',
  catalog_scope: 'Catalogo cargado en la sesion actual',
  cut_off_date: '',
  scope_notes: '',
}

interface DiagnosticoState {
  sessionId: string | null
  fileName: string | null
  sheets: string[]
  selectedSheet: string | null
  totalRows: number
  colCount: number
  previewRows: Record<string, string>[]
  columns: ColumnProfile[]
  analysisCatalog: AnalysisCatalogItem[]
  columnConfigs: ColumnAnalysisConfig[]
  documentContext: DocumentContext
  jobId: string | null
  jobProgress: number
  jobStatus: 'idle' | 'running' | 'done' | 'error'
  jobError: string | null
  results: SessionResults | null
  currentStep: WizardStep
  setUploadResult: (sessionId: string, sheets: string[], fileName: string, rowCount: number, colCount: number, previewRows: Record<string, string>[]) => void
  setSelectedSheet: (sheet: string) => void
  updateSheetData: (rowCount: number, colCount: number, previewRows: Record<string, string>[]) => void
  setColumns: (columns: ColumnProfile[], totalRows: number) => void
  setAnalysisCatalog: (catalog: AnalysisCatalogItem[]) => void
  setColumnConfigs: (configs: ColumnAnalysisConfig[]) => void
  updateDocumentContext: (context: Partial<DocumentContext>) => void
  setJob: (jobId: string) => void
  setJobProgress: (progress: number, status?: 'running' | 'done' | 'error', error?: string) => void
  setResults: (results: SessionResults) => void
  goToStep: (step: WizardStep) => void
  nextStep: () => void
  prevStep: () => void
  reset: () => void
}

const initialState = {
  sessionId: null,
  fileName: null,
  sheets: [],
  selectedSheet: null,
  totalRows: 0,
  colCount: 0,
  previewRows: [],
  columns: [],
  analysisCatalog: [],
  columnConfigs: [],
  documentContext: defaultDocumentContext,
  jobId: null,
  jobProgress: 0,
  jobStatus: 'idle' as const,
  jobError: null,
  results: null,
  currentStep: 'upload' as WizardStep,
}

export const useDiagnosticoStore = create<DiagnosticoState>((set, get) => ({
  ...initialState,

  setUploadResult: (sessionId, sheets, fileName, rowCount, colCount, previewRows) =>
    set({
      sessionId,
      sheets,
      fileName,
      selectedSheet: sheets[0] ?? null,
      totalRows: rowCount,
      colCount,
      previewRows,
      documentContext: {
        ...defaultDocumentContext,
        catalog_scope: `${rowCount.toLocaleString()} registros del archivo ${fileName}`,
      },
    }),

  setSelectedSheet: (sheet) => set({ selectedSheet: sheet }),
  updateSheetData: (rowCount, colCount, previewRows) => set({ totalRows: rowCount, colCount, previewRows }),

  setColumns: (columns, totalRows) => {
    const configs: ColumnAnalysisConfig[] = columns.map((col) => ({
      col_name: col.name,
      selected_analyses: col.analysis_states.map((state) => ({
        analysis_id: state.analysis_id,
        enabled: state.state === 'recommended',
        params: {},
      })),
    }))
    set({ columns, totalRows, columnConfigs: configs })
  },

  setAnalysisCatalog: (catalog) => set({ analysisCatalog: catalog }),
  setColumnConfigs: (configs) => set({ columnConfigs: configs }),
  updateDocumentContext: (context) => set({ documentContext: { ...get().documentContext, ...context } }),

  setJob: (jobId) => set({ jobId, jobProgress: 0, jobStatus: 'running', jobError: null }),
  setJobProgress: (progress, status = 'running', error) => set({ jobProgress: progress, jobStatus: status, jobError: error ?? null }),
  setResults: (results) => set({ results }),

  goToStep: (step) => set({ currentStep: step }),
  nextStep: () => {
    const idx = STEP_ORDER.indexOf(get().currentStep)
    if (idx < STEP_ORDER.length - 1) set({ currentStep: STEP_ORDER[idx + 1] })
  },
  prevStep: () => {
    const idx = STEP_ORDER.indexOf(get().currentStep)
    if (idx > 0) set({ currentStep: STEP_ORDER[idx - 1] })
  },
  reset: () => set(initialState),
}))

