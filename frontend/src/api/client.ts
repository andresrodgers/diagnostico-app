import axios from 'axios'
import type {
  AnalysisCatalogItem,
  AnalyzeRequest,
  JobStatus,
  ProfilingResponse,
  SessionResults,
  UploadResponse,
} from './types'

export const api = axios.create({
  baseURL: '',
  timeout: 120_000,
})

export const uploadExcel = (file: File) => {
  const form = new FormData()
  form.append('file', file)
  return api.post<UploadResponse>('/api/upload', form)
}

export const selectSheet = (sessionId: string, sheetName: string) =>
  api.post(`/api/upload/${sessionId}/sheet`, null, {
    params: { sheet_name: sheetName },
  })

export const getAnalysisCatalog = () =>
  api.get<AnalysisCatalogItem[]>('/api/analysis-catalog')

export const profileSession = (sessionId: string, sheetName: string = '') =>
  api.post<ProfilingResponse>('/api/profile', null, {
    params: { session_id: sessionId, sheet_name: sheetName },
  })

export const startAnalysis = (req: AnalyzeRequest) =>
  api.post<{ job_id: string }>('/api/analyze', req)

export const pollStatus = (jobId: string) =>
  api.get<JobStatus>(`/api/status/${jobId}`)

export const getResults = (sessionId: string) =>
  api.get<SessionResults>(`/api/results/${sessionId}`)

export const exportPdf = (sessionId: string) =>
  api.get(`/api/export/pdf/${sessionId}`, { responseType: 'blob' })

