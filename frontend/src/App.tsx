import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { WizardLayout } from '@/components/layout/WizardLayout'
import { UploadPage } from '@/pages/UploadPage'
import { ProfilingPage } from '@/pages/ProfilingPage'
import { ConfigurePage } from '@/pages/ConfigurePage'
import { DashboardPage } from '@/pages/DashboardPage'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/upload" replace />} />
        <Route element={<WizardLayout />}>
          <Route path="/upload"    element={<UploadPage />} />
          <Route path="/profiling" element={<ProfilingPage />} />
          <Route path="/configure" element={<ConfigurePage />} />
          <Route path="/dashboard" element={<DashboardPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/upload" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
