import { useEffect, useState } from 'react'
import {
  Activity,
  AlertCircle,
  Check,
  ChevronDown,
  ChevronUp,
  Clock,
  Code2,
  Copy,
  Database,
  Download,
  HelpCircle,
  Send,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Trash2,
} from 'lucide-react'
import { GroundedChart } from '../components/GroundedChart'
import type { AnalystContext, AnalystQueryResponse, Language, ShowcaseExample } from '../types'
import { formatNumber, toLocaleDigits } from '../utils/format'

interface Props {
  lang: Language
  initialQuestion?: string | null
  onConsumedInitial?: () => void
}

interface TurnEntry {
  id: string
  question: string
  response: AnalystQueryResponse
}

export function AnalystPage({ lang, initialQuestion, onConsumedInitial }: Props) {
  const [examples, setExamples] = useState<ShowcaseExample[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)
  const [history, setHistory] = useState<TurnEntry[]>([])
  const [context, setContext] = useState<AnalystContext | undefined>(undefined)
  const [expandedSqlId, setExpandedSqlId] = useState<string | null>(null)
  const [expandedTraceId, setExpandedTraceId] = useState<string | null>(null)
  const [copiedId, setCopiedId] = useState<string | null>(null)

  useEffect(() => {
    fetch('/api/analyst/examples')
      .then((r) => r.json())
      .then((d) => setExamples(d.examples || []))
      .catch(() => {})
  }, [])

  const submitQuestion = async (questionText: string) => {
    const trimmed = questionText.trim()
    if (!trimmed || loading) return
    setLoading(true)
    setErrorMsg(null)
    setInput('')

    try {
      const res = await fetch('/api/analyst/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question: trimmed,
          language: lang,
          context,
        }),
      })
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      const data = (await res.json()) as AnalystQueryResponse
      const turnId = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`
      setHistory((prev) => [...prev, { id: turnId, question: trimmed, response: data }])
      setContext(data.next_context)
      setExpandedTraceId(turnId)
    } catch {
      setErrorMsg(
        lang === 'fa'
          ? 'ارتباط با سرویس تحلیلگر برقرار نشد. لطفاً دوباره تلاش کنید.'
          : 'Unable to reach the analytical service. Please retry.'
      )
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (initialQuestion) {
      submitQuestion(initialQuestion)
      onConsumedInitial?.()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialQuestion])

  const handleCopySql = (id: string, sql: string) => {
    navigator.clipboard?.writeText(sql)
    setCopiedId(id)
    setTimeout(() => setCopiedId(null), 1500)
  }

  const handleDownloadCsv = (cols: string[], rows: Array<Array<unknown>>, intent: string) => {
    const escape = (v: unknown) => `"${String(v ?? '').replace(/"/g, '""')}"`
    const csv = [cols.map(escape).join(','), ...rows.map((r) => r.map(escape).join(','))].join('\n')
    const blob = new Blob(['\uFEFF' + csv], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `datapilot-${intent || 'result'}.csv`
    a.click()
    URL.revokeObjectURL(url)
  }

  const resetChat = () => {
    setHistory([])
    setContext(undefined)
    setErrorMsg(null)
  }

  return (
    <div className="space-y-5">
      {/* Prompt Input & Examples Box */}
      <section className="rounded-2xl border border-[#E6E8F0] bg-white p-5 shadow-xs">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className="inline-flex h-8 w-8 items-center justify-center rounded-xl bg-[#5B2CE0]/10 text-[#5B2CE0]">
              <Sparkles className="h-4 w-4" />
            </span>
            <div>
              <h2 className="text-sm font-bold text-[#1A2035]">
                {lang === 'fa' ? 'تحلیلگر هوشمند داده (Persian & English Text-to-SQL)' : 'AI Data Analyst (Bilingual Text-to-SQL)'}
              </h2>
              <p className="text-xs text-[#64748B]">
                {lang === 'fa'
                  ? 'پرسش خود را به فارسی یا انگلیسی بنویسید؛ SQL اعتبارسنجی‌شده، جدول واقعی، نمودار و گزارش مراحل را ببینید.'
                  : 'Ask in Persian or English — every answer returns validated SQL, real query rows, grounded charts, and agent trace.'}
              </p>
            </div>
          </div>

          {history.length > 0 && (
            <button
              type="button"
              onClick={resetChat}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#E6E8F0] px-3 py-1.5 text-xs font-semibold text-[#525D78] transition hover:bg-rose-50 hover:text-rose-700"
            >
              <Trash2 className="h-3.5 w-3.5" />
              {lang === 'fa' ? 'شروع گفت‌وگوی جدید' : 'Reset Session'}
            </button>
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault()
            submitQuestion(input)
          }}
          className="flex flex-col gap-2.5 sm:flex-row"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={
              lang === 'fa'
                ? 'مثال: فروش ماه گذشته چقدر بوده؟ یا کدوم منطقه بیشترین تاخیر در ارسال سفارش رو داشته؟'
                : 'Example: Which categories contributed most to the monthly decline?'
            }
            className="flex-1 rounded-xl border border-[#E6E8F0] bg-[#F8F9FC] px-4 py-3 text-sm text-[#1A2035] placeholder:text-[#94A3B8] focus:border-[#5B2CE0] focus:bg-white focus:outline-none"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#5B2CE0] px-5 py-3 text-sm font-semibold text-white shadow-xs transition hover:bg-[#4B21C2] disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            {loading ? (lang === 'fa' ? 'در حال تحلیل...' : 'Analyzing...') : lang === 'fa' ? 'اجرای تحلیل' : 'Run Analysis'}
          </button>
        </form>

        {/* Showcase Chips */}
        <div className="mt-4">
          <p className="mb-2 text-[11px] font-semibold text-[#64748B]">
            {lang === 'fa' ? 'پرسش‌های آماده قابل کلیک (با خروجی واقعی SQL):' : 'Reproducible showcase questions (live SQL):'}
          </p>
          <div className="flex flex-wrap gap-2">
            {examples.map((ex) => {
              const q = lang === 'fa' ? ex.question_fa : ex.question_en
              const isSec = ex.id === 'ex_security_test'
              return (
                <button
                  key={ex.id}
                  type="button"
                  disabled={loading}
                  onClick={() => submitQuestion(q)}
                  className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition ${
                    isSec
                      ? 'border-rose-200 bg-rose-50/70 text-rose-700 hover:bg-rose-100'
                      : 'border-[#E6E8F0] bg-[#F8F9FC] text-[#1A2035] hover:border-[#5B2CE0]/40 hover:bg-[#5B2CE0]/5 hover:text-[#5B2CE0]'
                  }`}
                >
                  <span className="rounded-md bg-white/80 px-1.5 py-0.5 text-[10px] font-bold text-[#5B2CE0]">
                    {lang === 'fa' ? ex.tag_fa : ex.tag_en}
                  </span>
                  <span>{q}</span>
                </button>
              )
            })}
          </div>
        </div>
      </section>

      {errorMsg && (
        <div className="flex items-center gap-2 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {loading && (
        <div className="space-y-3 rounded-2xl border border-[#E6E8F0] bg-white p-6 shadow-xs">
          <div className="flex items-center gap-2 text-xs font-semibold text-[#5B2CE0]">
            <Activity className="h-4 w-4 animate-spin" />
            <span>
              {lang === 'fa'
                ? 'در حال اعتبارسنجی AST، اجرای SQL روی پایگاه‌داده فقط‌خواندنی و نگاشت نمودار...'
                : 'Validating SQLGlot AST, executing read-only SQLite query, and grounding chart...'}
            </span>
          </div>
          <div className="h-24 animate-pulse rounded-xl bg-[#F8F9FC]" />
        </div>
      )}

      {!loading && history.length === 0 && (
        <div className="rounded-2xl border border-dashed border-[#CBD5E1] bg-white/70 p-8 text-center">
          <Sparkles className="mx-auto mb-2.5 h-8 w-8 text-[#5B2CE0]" />
          <h3 className="text-sm font-bold text-[#1A2035]">
            {lang === 'fa' ? 'آماده پاسخ به سوالات مدیریتی و عملیاتی شما' : 'Ready for executive & operational questions'}
          </h3>
          <p className="mx-auto mt-1 max-w-xl text-xs leading-relaxed text-[#64748B]">
            {lang === 'fa'
              ? 'روی یکی از پرسش‌های آماده بالا کلیک کنید یا سوال خود را تایپ کنید. تمام اعداد از دیتابیس مصنوعی پارس‌کالا اکسپرس با تاریخ مرجع ۲۰۲۶-۰۳-۳۱ محاسبه می‌شوند.'
              : 'Click any showcase chip above or type your own question. Every number is computed via read-only SQL against the ParsKala Express dataset (reference date 2026-03-31).'}
          </p>
        </div>
      )}

      {/* Results Stream (newest first for immediate visibility) */}
      <div className="space-y-6">
        {[...history].reverse().map((turn) => {
          const r = turn.response
          const isSqlOpen = expandedSqlId === turn.id
          const isTraceOpen = expandedTraceId === turn.id

          return (
            <article key={turn.id} className="space-y-4 rounded-2xl border border-[#E6E8F0] bg-white p-5 shadow-xs">
              {/* User Question Header */}
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E6E8F0] pb-3">
                <div className="flex items-center gap-2">
                  <span className="rounded-lg bg-[#5B2CE0] px-2.5 py-1 text-[11px] font-bold text-white">
                    {lang === 'fa' ? 'پرسش' : 'Query'}
                  </span>
                  <h3 className="text-sm font-bold text-[#1A2035]">{turn.question}</h3>
                </div>
                <div className="flex flex-wrap items-center gap-2 text-[11px] text-[#64748B]">
                  <span className="inline-flex items-center gap-1 rounded-full bg-[#F8F9FC] px-2.5 py-1">
                    <Clock className="h-3 w-3 text-[#5B2CE0]" />
                    {toLocaleDigits(r.total_ms.toFixed(1), lang)} ms
                  </span>
                  <span className="rounded-full bg-[#F8F9FC] px-2.5 py-1 font-medium">
                    {r.mode === 'demo_deterministic'
                      ? lang === 'fa'
                        ? 'دموی قطعی (SQL واقعی)'
                        : 'Deterministic Demo (Live SQL)'
                      : r.mode}
                  </span>
                </div>
              </div>

              {/* Refused State */}
              {r.status === 'refused' && (
                <div className="rounded-2xl border border-rose-200 bg-rose-50/80 p-4">
                  <div className="flex items-start gap-3">
                    <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
                    <div className="space-y-1.5">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-sm font-bold text-rose-800">
                          {lang === 'fa' ? 'مسدودسازی توسط دیوار آتش امنیتی SQL' : 'Blocked by SQL Security Policy'}
                        </span>
                        {r.rejection_code && (
                          <code dir="ltr" className="rounded-md bg-rose-100 px-2 py-0.5 font-mono text-[11px] font-semibold text-rose-800">
                            {r.rejection_code}
                          </code>
                        )}
                      </div>
                      <p className="text-xs leading-relaxed text-rose-700">
                        {lang === 'fa' ? r.answer_fa : r.answer_en}
                      </p>
                    </div>
                  </div>
                </div>
              )}

              {/* Clarification State */}
              {r.status === 'clarification_needed' && (
                <div className="rounded-2xl border border-amber-200 bg-amber-50/70 p-4">
                  <div className="flex items-start gap-3">
                    <HelpCircle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
                    <div className="space-y-3">
                      <p className="text-xs font-medium text-amber-900">
                        {lang === 'fa' ? r.answer_fa : r.answer_en}
                      </p>
                      <div className="flex flex-wrap gap-2">
                        {r.clarification_options.map((opt, i) => (
                          <button
                            key={i}
                            type="button"
                            onClick={() => submitQuestion(lang === 'fa' ? opt.query_fa : opt.query_en)}
                            className="rounded-xl border border-amber-300 bg-white px-3 py-1.5 text-xs font-semibold text-[#1A2035] transition hover:border-[#5B2CE0] hover:text-[#5B2CE0]"
                          >
                            {lang === 'fa' ? opt.label_fa : opt.label_en}
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* Unsupported / Error State */}
              {(r.status === 'unsupported' || r.status === 'error') && (
                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4 text-xs leading-relaxed text-slate-700">
                  {lang === 'fa' ? r.answer_fa : r.answer_en}
                </div>
              )}

              {/* Success State */}
              {r.status === 'success' && (
                <>
                  {/* Executive Answer & KPIs */}
                  <div className="rounded-2xl border border-[#5B2CE0]/15 bg-[#5B2CE0]/[0.03] p-4">
                    <p className="text-sm leading-relaxed font-medium text-[#1A2035]">
                      {lang === 'fa' ? r.answer_fa : r.answer_en}
                    </p>

                    {r.kpis.length > 0 && (
                      <div className="mt-3 grid gap-2.5 sm:grid-cols-3">
                        {r.kpis.map((k, idx) => (
                          <div key={idx} className="rounded-xl border border-[#E6E8F0] bg-white px-3.5 py-2.5">
                            <div className="text-[11px] font-medium text-[#64748B]">
                              {lang === 'fa' ? k.label_fa : k.label_en}
                            </div>
                            <div className="mt-1 flex items-center justify-between gap-2">
                              <span className="text-sm font-extrabold tabular-nums text-[#1A2035]">
                                {lang === 'fa' ? toLocaleDigits(k.formatted_fa, 'fa') : k.formatted_en}
                              </span>
                              {k.delta_pct !== null && k.delta_pct !== undefined && (
                                <span
                                  className={`rounded-full px-2 py-0.5 text-[10px] font-bold tabular-nums ${
                                    k.delta_pct >= 0
                                      ? 'bg-emerald-50 text-emerald-700'
                                      : 'bg-rose-50 text-rose-700'
                                  }`}
                                >
                                  {k.delta_pct >= 0 ? '+' : ''}
                                  {toLocaleDigits(k.delta_pct.toFixed(2), lang)}%
                                </span>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}

                    {(r.causal_note_en || r.causal_note_fa) && (
                      <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50/70 px-3 py-2 text-[11px] text-amber-900">
                        {lang === 'fa' ? r.causal_note_fa : r.causal_note_en}
                      </div>
                    )}
                  </div>

                  {/* Grounded Chart */}
                  {r.chart && <GroundedChart chart={r.chart} lang={lang} />}

                  {/* Actual SQL Result Table */}
                  {r.columns.length > 0 && (
                    <div className="space-y-2">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-xs font-bold text-[#1A2035]">
                          {lang === 'fa'
                            ? `جدول خروجی واقعی (${formatNumber(r.row_count, 'fa')} سطر)`
                            : `Query Result Table (${formatNumber(r.row_count, 'en')} rows)`}
                        </span>
                        <button
                          type="button"
                          onClick={() => handleDownloadCsv(r.columns, r.rows, r.intent)}
                          className="inline-flex items-center gap-1 rounded-lg border border-[#E6E8F0] px-2.5 py-1 text-[11px] font-semibold text-[#525D78] transition hover:bg-[#F8F9FC] hover:text-[#1A2035]"
                        >
                          <Download className="h-3.5 w-3.5" />
                          CSV
                        </button>
                      </div>

                      <div
                        tabIndex={0}
                        role="region"
                        aria-label={lang === 'fa' ? 'جدول نتایج پرس‌وجو' : 'Query result rows'}
                        className="table-scroll max-h-72 rounded-xl border border-[#E6E8F0]"
                      >
                        <table className="w-full border-collapse text-start text-xs">
                          <thead className="sticky top-0 bg-[#F8F9FC] text-[#525D78]">
                            <tr>
                              {r.columns.map((col) => (
                                <th key={col} scope="col" className="border-b border-[#E6E8F0] px-3 py-2 text-start font-mono text-[11px] font-semibold">
                                  {col}
                                </th>
                              ))}
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-[#E6E8F0]">
                            {r.rows.map((row, ri) => (
                              <tr key={ri} className="hover:bg-[#F8F9FC]">
                                {row.map((cell, ci) => (
                                  <td key={ci} className="whitespace-nowrap px-3 py-2 tabular-nums text-[#1A2035]">
                                    {typeof cell === 'number'
                                      ? formatNumber(cell, lang)
                                      : String(cell ?? '—')}
                                  </td>
                                ))}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  )}

                  {/* Follow-up Suggestions */}
                  {r.followup_suggestions.length > 0 && (
                    <div className="flex flex-wrap items-center gap-2 pt-1">
                      <span className="text-[11px] font-semibold text-[#64748B]">
                        {lang === 'fa' ? 'ادامه تحلیل (Follow-up):' : 'Suggested follow-up:'}
                      </span>
                      {r.followup_suggestions.map((f, idx) => (
                        <button
                          key={idx}
                          type="button"
                          onClick={() => submitQuestion(lang === 'fa' ? f.query_fa : f.query_en)}
                          className="rounded-full border border-[#5B2CE0]/30 bg-[#5B2CE0]/5 px-3 py-1 text-xs font-semibold text-[#5B2CE0] transition hover:bg-[#5B2CE0] hover:text-white"
                        >
                          {lang === 'fa' ? f.label_fa : f.label_en}
                        </button>
                      ))}
                    </div>
                  )}
                </>
              )}

              {/* Metadata Pills + Expandable SQL & Structured Agent Trace */}
              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#E6E8F0] pt-3">
                <div className="flex flex-wrap items-center gap-2 text-[11px]">
                  {r.tables_used.length > 0 && (
                    <span className="inline-flex items-center gap-1 rounded-lg bg-[#F8F9FC] px-2.5 py-1 text-[#525D78]">
                      <Database className="h-3 w-3 text-[#5B2CE0]" />
                      <span className="font-mono">{r.tables_used.join(', ')}</span>
                    </span>
                  )}
                  {r.metrics_used.length > 0 && (
                    <span className="inline-flex items-center gap-1 rounded-lg bg-[#F8F9FC] px-2.5 py-1 text-[#525D78]">
                      <ShieldCheck className="h-3 w-3 text-emerald-600" />
                      <span>{r.metrics_used.join(', ')}</span>
                    </span>
                  )}
                </div>

                <div className="flex items-center gap-2">
                  {r.sql && (
                    <button
                      type="button"
                      onClick={() => setExpandedSqlId(isSqlOpen ? null : turn.id)}
                      className="inline-flex items-center gap-1 rounded-lg border border-[#E6E8F0] px-2.5 py-1 text-[11px] font-semibold text-[#1A2035] hover:bg-[#F8F9FC]"
                    >
                      <Code2 className="h-3.5 w-3.5 text-[#5B2CE0]" />
                      {lang === 'fa' ? 'مشاهده SQL و فرضیات' : 'SQL & Assumptions'}
                      {isSqlOpen ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
                    </button>
                  )}

                  {r.trace.length > 0 && (
                    <button
                      type="button"
                      onClick={() => setExpandedTraceId(isTraceOpen ? null : turn.id)}
                      className="inline-flex items-center gap-1 rounded-lg border border-[#E6E8F0] px-2.5 py-1 text-[11px] font-semibold text-[#1A2035] hover:bg-[#F8F9FC]"
                    >
                      <Activity className="h-3.5 w-3.5 text-[#5B2CE0]" />
                      {lang === 'fa' ? 'بازرس مراحل عامل' : 'Agent Trace'}
                      {isTraceOpen ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
                    </button>
                  )}
                </div>
              </div>

              {isSqlOpen && r.sql && (
                <div className="space-y-3 rounded-xl border border-[#E6E8F0] bg-[#F8F9FC] p-4">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-[#1A2035]">
                      {lang === 'fa' ? 'پرس‌وجوی SQL تاییدشده (فقط‌خواندنی)' : 'Validated Read-Only SQL'}
                    </span>
                    <button
                      type="button"
                      onClick={() => handleCopySql(turn.id, r.sql || '')}
                      className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-[11px] font-semibold text-[#525D78] ring-1 ring-[#E6E8F0] hover:text-[#1A2035]"
                    >
                      {copiedId === turn.id ? <Check className="h-3 w-3 text-emerald-600" /> : <Copy className="h-3 w-3" />}
                      {copiedId === turn.id ? (lang === 'fa' ? 'کپی شد' : 'Copied') : lang === 'fa' ? 'کپی' : 'Copy'}
                    </button>
                  </div>
                  <pre dir="ltr" className="overflow-x-auto rounded-xl bg-[#0F172A] p-3.5 font-mono text-xs leading-relaxed text-slate-100">
                    {r.sql}
                  </pre>
                  {(lang === 'fa' ? r.assumptions_fa : r.assumptions_en).length > 0 && (
                    <div>
                      <p className="mb-1 text-[11px] font-bold text-[#525D78]">
                        {lang === 'fa' ? 'فرضیات محاسباتی:' : 'Assumptions:'}
                      </p>
                      <ul className="list-inside list-disc space-y-0.5 text-[11px] text-[#525D78]">
                        {(lang === 'fa' ? r.assumptions_fa : r.assumptions_en).map((a, idx) => (
                          <li key={idx}>{a}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {isTraceOpen && r.trace.length > 0 && (
                <div className="rounded-xl border border-[#E6E8F0] bg-[#F8F9FC] p-4">
                  <h4 className="mb-3 text-xs font-bold text-[#1A2035]">
                    {lang === 'fa' ? 'گزارش ساختاریافته مراحل عامل (بدون زنجیره افکار پنهان)' : 'Structured Finite-State Agent Inspector'}
                  </h4>
                  <ol className="space-y-2">
                    {r.trace.map((ev, i) => (
                      <li
                        key={i}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#E6E8F0] bg-white px-3.5 py-2 text-xs"
                      >
                        <div className="flex items-center gap-2.5">
                          <span
                            className={`h-2 w-2 rounded-full ${
                              ev.status === 'completed'
                                ? 'bg-emerald-500'
                                : ev.status === 'refused'
                                  ? 'bg-rose-500'
                                  : ev.status === 'clarification'
                                    ? 'bg-amber-500'
                                    : 'bg-slate-400'
                            }`}
                          />
                          <span className="font-bold text-[#1A2035]">
                            {lang === 'fa' ? ev.label_fa : ev.label_en}
                          </span>
                          <span className="text-[#525D78]">{lang === 'fa' ? ev.summary_fa : ev.summary_en}</span>
                        </div>
                        <span className="font-mono text-[11px] tabular-nums text-[#64748B]">
                          {toLocaleDigits(ev.duration_ms.toFixed(2), lang)} ms
                        </span>
                      </li>
                    ))}
                  </ol>
                </div>
              )}
            </article>
          )
        })}
      </div>
    </div>
  )
}
