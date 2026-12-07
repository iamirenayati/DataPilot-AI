import { useEffect, useState } from 'react'
import {
  BarChart3,
  BookOpen,
  Database,
  HelpCircle,
  Languages,
  LayoutDashboard,
  RotateCcw,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { QuickTourDialog } from './components/QuickTourDialog'
import { AnalystPage } from './pages/AnalystPage'
import { EvaluationPage } from './pages/EvaluationPage'
import { ExplorerPage } from './pages/ExplorerPage'
import { OverviewPage } from './pages/OverviewPage'
import type { HealthInfo, Language } from './types'
import { formatNumber, toLocaleDigits } from './utils/format'

type TabKey = 'overview' | 'analyst' | 'explorer' | 'evaluation'

export function App() {
  const [lang, setLang] = useState<Language>('fa')
  const [tab, setTab] = useState<TabKey>('overview')
  const [health, setHealth] = useState<HealthInfo | null>(null)
  const [tourOpen, setTourOpen] = useState(false)
  const [pendingQuestion, setPendingQuestion] = useState<string | null>(null)
  const [resetSeed, setResetSeed] = useState(0)

  useEffect(() => {
    document.documentElement.lang = lang
    document.documentElement.dir = lang === 'fa' ? 'rtl' : 'ltr'
    document.title =
      lang === 'fa'
        ? 'DataPilot AI | دستیار هوشمند تحلیل داده'
        : 'DataPilot AI | Agentic BI Analyst'
  }, [lang])

  useEffect(() => {
    fetch('/api/health')
      .then((r) => r.json())
      .then((d: HealthInfo) => setHealth(d))
      .catch(() => {})
  }, [])

  const handleAskAI = (question: string) => {
    setPendingQuestion(question)
    setTab('analyst')
  }

  const handleResetDemo = () => {
    setPendingQuestion(null)
    setResetSeed((s) => s + 1)
    setTab('overview')
  }

  const tabs: Array<{ key: TabKey; label_fa: string; label_en: string; icon: typeof LayoutDashboard }> = [
    { key: 'overview', label_fa: 'نمای کلی', label_en: 'Overview', icon: LayoutDashboard },
    { key: 'analyst', label_fa: 'تحلیلگر هوشمند AI', label_en: 'AI Analyst', icon: Sparkles },
    { key: 'explorer', label_fa: 'کاوشگر داده و اسکیما', label_en: 'Data Explorer', icon: Database },
    { key: 'evaluation', label_fa: 'ارزیابی و امنیت', label_en: 'Evaluation & Security', icon: ShieldCheck },
  ]

  return (
    <div className="min-h-screen bg-[#F8F9FC] text-[#1A2035]">
      {/* Top Executive Header */}
      <header className="sticky top-0 z-30 border-b border-[#E6E8F0] bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <img
              src="/datapilot-logo.png"
              alt="DataPilot AI"
              className="h-9 w-auto rounded-lg object-contain"
            />
            <div className="hidden border-s border-[#E6E8F0] ps-3 sm:block">
              <div className="text-xs font-bold text-[#1A2035]">
                {lang === 'fa' ? 'پارس‌کالا اکسپرس — هوش تجاری عامل‌محور' : 'ParsKala Express — Agentic BI'}
              </div>
              <div className="text-[11px] text-[#64748B]">
                {lang === 'fa'
                  ? `داده مصنوعی قطعی (${health ? formatNumber(health.total_orders, 'fa') : '۷,۲۰۰'} سفارش) · مرجع ${toLocaleDigits(health?.demo_reference_date || '2026-03-31', 'fa')}`
                  : `Synthetic Warehouse (${health ? formatNumber(health.total_orders, 'en') : '7,200'} orders) · Ref ${health?.demo_reference_date || '2026-03-31'}`}
              </div>
            </div>
          </div>

          {/* Right Status & Controls */}
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-[#5B2CE0]/20 bg-[#5B2CE0]/8 px-3 py-1 text-[11px] font-semibold text-[#5B2CE0]">
              <BarChart3 className="h-3.5 w-3.5" />
              {health?.execution_mode === 'demo_deterministic' || !health
                ? lang === 'fa'
                  ? 'حالت دموی قطعی — SQL واقعی'
                  : 'Deterministic Demo — Live SQL'
                : lang === 'fa'
                  ? `مدل زنده · ${health.llm_model || health.execution_mode}`
                  : `Live LLM · ${health.llm_model || health.execution_mode}`}
            </span>

            <button
              type="button"
              onClick={() => setTourOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#E6E8F0] bg-white px-3 py-1.5 text-xs font-semibold text-[#1A2035] transition hover:bg-[#F8F9FC]"
            >
              <HelpCircle className="h-3.5 w-3.5 text-[#5B2CE0]" />
              <span>{lang === 'fa' ? 'راهنمای سریع' : 'How it works'}</span>
            </button>

            <button
              type="button"
              onClick={handleResetDemo}
              title={lang === 'fa' ? 'بازنشانی دمو' : 'Reset demo'}
              className="inline-flex items-center gap-1 rounded-xl border border-[#E6E8F0] bg-white px-2.5 py-1.5 text-xs font-semibold text-[#525D78] transition hover:bg-[#F8F9FC] hover:text-[#1A2035]"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              <span className="hidden md:inline">{lang === 'fa' ? 'بازنشانی' : 'Reset'}</span>
            </button>

            <button
              type="button"
              onClick={() => setLang((prev) => (prev === 'fa' ? 'en' : 'fa'))}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#1A2035] px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-[#2E3858]"
            >
              <Languages className="h-3.5 w-3.5" />
              <span>{lang === 'fa' ? 'EN' : 'فا'}</span>
            </button>
          </div>
        </div>

        {/* Navigation Tabs */}
        <nav aria-label={lang === 'fa' ? 'ناوبری اصلی' : 'Primary Navigation'} className="border-t border-[#E6E8F0] bg-white">
          <div className="mx-auto flex max-w-7xl gap-1 overflow-x-auto px-4 sm:px-6">
            {tabs.map((item) => {
              const Icon = item.icon
              const active = tab === item.key
              return (
                <button
                  key={item.key}
                  type="button"
                  onClick={() => setTab(item.key)}
                  className={`inline-flex shrink-0 items-center gap-2 border-b-2 px-4 py-3 text-xs font-bold transition ${
                    active
                      ? 'border-[#5B2CE0] text-[#5B2CE0]'
                      : 'border-transparent text-[#525D78] hover:text-[#1A2035]'
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  <span>{lang === 'fa' ? item.label_fa : item.label_en}</span>
                </button>
              )
            })}
          </div>
        </nav>
      </header>

      {/* Main Content */}
      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {tab === 'overview' && <OverviewPage key={`ov-${resetSeed}`} lang={lang} onAskAI={handleAskAI} />}
        {tab === 'analyst' && (
          <AnalystPage
            key={`an-${resetSeed}`}
            lang={lang}
            initialQuestion={pendingQuestion}
            onConsumedInitial={() => setPendingQuestion(null)}
          />
        )}
        {tab === 'explorer' && <ExplorerPage lang={lang} />}
        {tab === 'evaluation' && <EvaluationPage lang={lang} />}
      </main>

      {/* Footer Attribution */}
      <footer className="mt-10 border-t border-[#E6E8F0] bg-white py-5 text-xs text-[#64748B]">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 sm:px-6">
          <div className="flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-[#5B2CE0]" />
            <span>
              {lang === 'fa'
                ? 'DataPilot AI — توسعه‌یافته توسط امیرحسین عنایتی · مبتنی بر هسته متن‌باز FastBI (مجوز MIT) با دیوار آتش SQLGlot + SQLite فقط‌خواندنی'
                : 'DataPilot AI — Built by Amir Hossein Enayati · Grounded on FastBI (MIT) with original SQLGlot AST + Read-Only SQLite Engine'}
            </span>
          </div>
          <span className="font-mono text-[11px]">
            {lang === 'fa' ? 'حالت مهمان · بدون نوشتن در DB' : 'Guest Mode · Read-Only DB'}
          </span>
        </div>
      </footer>

      <QuickTourDialog open={tourOpen} onClose={() => setTourOpen(false)} lang={lang} />
    </div>
  )
}

export default App
