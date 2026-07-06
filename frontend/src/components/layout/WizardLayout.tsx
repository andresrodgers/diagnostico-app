import { Outlet, useNavigate } from 'react-router-dom'
import { BarChart3, Check, FileSpreadsheet, Search, Settings } from 'lucide-react'
import { clsx } from 'clsx'
import { useDiagnosticoStore, type WizardStep } from '@/store/diagnosticoStore'

const STEPS: { key: WizardStep; label: string; description: string; icon: React.ReactNode; path: string }[] = [
  { key: 'upload', label: 'Cargar archivo', description: 'Excel y hoja', icon: <FileSpreadsheet size={16} />, path: '/upload' },
  { key: 'profiling', label: 'Columnas', description: 'Perfilado y módulos', icon: <Search size={16} />, path: '/profiling' },
  { key: 'configure', label: 'Parámetros', description: 'Umbrales y alcance', icon: <Settings size={16} />, path: '/configure' },
  { key: 'dashboard', label: 'Resultados', description: 'KPIs, gráficas y PDF', icon: <BarChart3 size={16} />, path: '/dashboard' },
]

export function WizardLayout() {
  const currentStep = useDiagnosticoStore((s) => s.currentStep)
  const fileName = useDiagnosticoStore((s) => s.fileName)
  const navigate = useNavigate()
  const currentIdx = STEPS.findIndex((s) => s.key === currentStep)

  return (
    <div className="min-h-screen bg-[#F0F2F5] text-[#1A1A2E]">
      <aside className="fixed inset-y-0 left-0 z-40 flex w-56 flex-col bg-[#0D3B5E]">
        <div className="flex h-[60px] items-center border-b border-white/10 px-5">
          <div>
            <div className="text-sm font-semibold tracking-[0.24em] text-white">SLI</div>
            <div className="mt-0.5 text-[10px] font-medium uppercase tracking-[0.18em] text-[#4A9CC7]">Diagnóstico</div>
          </div>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-5">
          <p className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-widest text-white/30">Flujo</p>
          <ul className="space-y-1">
            {STEPS.map((step, idx) => {
              const isDone = idx < currentIdx
              const isActive = idx === currentIdx
              const canNavigate = isDone || isActive

              return (
                <li key={step.key}>
                  <button
                    type="button"
                    onClick={() => canNavigate && navigate(step.path)}
                    className={clsx(
                      'flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm font-medium transition-all',
                      isActive
                        ? 'bg-white/15 text-white'
                        : isDone
                          ? 'text-white/70 hover:bg-white/8 hover:text-white'
                          : 'cursor-default text-white/35'
                    )}
                  >
                    <span
                      className={clsx(
                        'flex h-7 w-7 shrink-0 items-center justify-center rounded-md',
                        isActive ? 'bg-[#4A9CC7] text-white' : isDone ? 'bg-white/12 text-white' : 'bg-white/5 text-white/35'
                      )}
                    >
                      {isDone ? <Check size={14} /> : step.icon}
                    </span>
                    <span className="min-w-0">
                      <span className="block truncate">{step.label}</span>
                      <span className="block truncate text-[11px] font-normal text-white/40">{step.description}</span>
                    </span>
                  </button>
                </li>
              )
            })}
          </ul>
        </nav>

        <div className="border-t border-white/10 px-5 py-4">
          <p className="text-[10px] text-white/25">SLI 3.0 · StockGI</p>
        </div>
      </aside>

      <header className="fixed left-56 right-0 top-0 z-30 flex h-[60px] items-center justify-between border-b border-[#E4E7EC] bg-white px-6">
        <div>
          <p className="text-sm font-medium text-[#344054]">Diagnóstico de catálogo</p>
          {fileName && <p className="mt-0.5 max-w-[560px] truncate text-xs text-[#6B7C93]">{fileName}</p>}
        </div>
        <div className="flex h-8 w-8 items-center justify-center rounded-full bg-[#0D3B5E] text-xs font-semibold text-white">SG</div>
      </header>

      <main className="ml-56 pt-[60px]">
        <div className="mx-auto w-full max-w-[1320px] px-6 py-6">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
