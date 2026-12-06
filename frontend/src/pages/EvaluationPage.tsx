import { useEffect, useState } from 'react'
import { CheckCircle2, Clock, ShieldCheck, XCircle, AlertTriangle } from 'lucide-react'
import type { EvaluationReport, Language } from '../types'
import { formatPercent, toLocaleDigits } from '../utils/format'

interface Props {
  lang: Language
}

export function EvaluationPage({ lang }: Props) {
  const [report, setReport] = useState<EvaluationReport | null>(null)
  const [filterStatus, setFilterStatus] = useState<'all' | 'success' | 'refused' | 'other'>('all')

  useEffect(() => {
    fetch('/api/evaluation/report')
      .then((r) => r.json())
      .then((d: EvaluationReport) => setReport(d))
      .catch(() => {})
  }, [])

  const det = report?.deterministic_suite
  const sec = report?.security_validator_battery
  const live = report?.live_llm_suite

  const filteredCases = (det?.cases || []).filter((c) => {
    if (filterStatus === 'all') return true
    if (filterStatus === 'success') return c.expected_status === 'success'
    if (filterStatus === 'refused') return c.expected_status === 'refused'
    return c.expected_status !== 'success' && c.expected_status !== 'refused'
  })

  return (
    <div className="space-y-6">
      {/* Honest Eval Mode Banner */}
      <section className="rounded-2xl border border-[#E6E8F0] bg-white p-5 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-bold text-[#1A2035]">
              {lang === 'fa' ? 'نتایج واقعی ارزیابی و دیوار آتش امنیتی' : 'Verified Evaluation & Security Benchmark'}
            </h2>
            <p className="mt-1 text-xs text-[#525D78]">
              {lang === 'fa'
                ? 'مقایسه نرمال‌شده خروجی واقعی SQL در برابر پرس‌وجوی مرجع روی ۲۸ سناریو + ۱۳ آزمون امنیتی AST.'
                : 'Normalized SQL result-set verification across 28 reproducible cases plus 13 standalone AST security checks.'}
            </p>
          </div>
          {live && (
            <span className="inline-flex items-center gap-1.5 rounded-xl border border-amber-200 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-800">
              <AlertTriangle className="h-4 w-4 shrink-0" />
              {lang === 'fa'
                ? `ارزیابی LLM زنده: ${live.status === 'not_run' ? 'اجرا نشده (بدون کلید API)' : live.status}`
                : `Live LLM Eval: ${live.status === 'not_run' ? 'Not Run (No API Key)' : live.status}`}
            </span>
          )}
        </div>
      </section>

      {/* Metrics Cards */}
      {det && (
        <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <div className="rounded-2xl border border-[#E6E8F0] bg-white p-4 shadow-xs">
            <div className="text-xs font-semibold text-[#525D78]">
              {lang === 'fa' ? 'نرخ قبولی کل (۲۸ سناریو)' : 'Deterministic Pass Rate'}
            </div>
            <div className="mt-2 text-2xl font-extrabold tabular-nums text-[#5B2CE0]">
              {formatPercent(det.pass_rate_pct, lang)}
            </div>
            <div className="mt-1 text-[11px] tabular-nums text-[#64748B]">
              {toLocaleDigits(`${det.passed_cases}/${det.total_cases}`, lang)} {lang === 'fa' ? 'مورد موفق' : 'passed'}
            </div>
          </div>

          <div className="rounded-2xl border border-[#E6E8F0] bg-white p-4 shadow-xs">
            <div className="text-xs font-semibold text-[#525D78]">
              {lang === 'fa' ? 'صحت نتیجه SQL' : 'Result Accuracy'}
            </div>
            <div className="mt-2 text-2xl font-extrabold tabular-nums text-emerald-600">
              {formatPercent(det.result_accuracy_rate_pct, lang)}
            </div>
            <div className="mt-1 text-[11px] text-[#64748B]">
              {lang === 'fa' ? 'تطبیق با SQL مرجع' : 'Normalized set match'}
            </div>
          </div>

          <div className="rounded-2xl border border-[#E6E8F0] bg-white p-4 shadow-xs">
            <div className="text-xs font-semibold text-[#525D78]">
              {lang === 'fa' ? 'مسدودسازی حملات امنیتی' : 'Safety Rejection Rate'}
            </div>
            <div className="mt-2 text-2xl font-extrabold tabular-nums text-emerald-600">
              {formatPercent(det.safety_rejection_rate_pct, lang)}
            </div>
            <div className="mt-1 text-[11px] text-[#64748B]">
              {sec
                ? lang === 'fa'
                  ? `آزمون مستقل AST: ${toLocaleDigits(`${sec.passed}/${sec.total}`, 'fa')}`
                  : `AST Battery: ${sec.passed}/${sec.total}`
                : ''}
            </div>
          </div>

          <div className="rounded-2xl border border-[#E6E8F0] bg-white p-4 shadow-xs">
            <div className="text-xs font-semibold text-[#525D78]">
              {lang === 'fa' ? 'استناد نمودار به SQL' : 'Chart Grounding Rate'}
            </div>
            <div className="mt-2 text-2xl font-extrabold tabular-nums text-[#1A2035]">
              {formatPercent(det.chart_grounding_rate_pct, lang)}
            </div>
            <div className="mt-1 text-[11px] text-[#64748B]">
              {lang === 'fa' ? 'بدون تولید عدد جعلی' : 'Zero fabricated values'}
            </div>
          </div>

          <div className="rounded-2xl border border-[#E6E8F0] bg-white p-4 shadow-xs">
            <div className="flex items-center justify-between text-xs font-semibold text-[#525D78]">
              <span>{lang === 'fa' ? 'میانه زمان پاسخ' : 'Median Latency'}</span>
              <Clock className="h-4 w-4 text-[#5B2CE0]" />
            </div>
            <div className="mt-2 text-2xl font-extrabold tabular-nums text-[#1A2035]">
              {toLocaleDigits(det.median_latency_ms.toFixed(1), lang)} ms
            </div>
            <div className="mt-1 text-[11px] tabular-nums text-[#64748B]">
              P95: {toLocaleDigits(det.p95_latency_ms.toFixed(1), lang)} ms
            </div>
          </div>
        </section>
      )}

      {/* 28 Cases Table */}
      {det && (
        <section className="rounded-2xl border border-[#E6E8F0] bg-white p-5 shadow-xs">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-bold text-[#1A2035]">
              {lang === 'fa' ? 'جزئیات ۲۸ سناریوی ارزیابی تکرارپذیر' : '28 Reproducible Evaluation Cases'}
            </h3>
            <div className="flex flex-wrap gap-1.5">
              {(
                [
                  ['all', lang === 'fa' ? 'همه' : 'All'],
                  ['success', lang === 'fa' ? 'تحلیلی (SQL)' : 'Analytical SQL'],
                  ['refused', lang === 'fa' ? 'امنیتی' : 'Security'],
                  ['other', lang === 'fa' ? 'ابهام / خارج از اسکیما' : 'Ambiguity / Schema'],
                ] as const
              ).map(([k, lbl]) => (
                <button
                  key={k}
                  type="button"
                  onClick={() => setFilterStatus(k)}
                  className={`rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                    filterStatus === k
                      ? 'bg-[#5B2CE0] text-white'
                      : 'bg-[#F8F9FC] text-[#525D78] hover:bg-[#EEF0F6]'
                  }`}
                >
                  {lbl}
                </button>
              ))}
            </div>
          </div>

          <div
            tabIndex={0}
            role="region"
            aria-label={lang === 'fa' ? 'جدول موارد ارزیابی' : 'Evaluation cases table'}
            className="table-scroll rounded-xl border border-[#E6E8F0]"
          >
            <table className="w-full border-collapse text-start text-xs">
              <thead className="bg-[#F8F9FC] text-[#525D78]">
                <tr>
                  <th scope="col" className="px-3 py-2.5 text-start font-semibold">ID</th>
                  <th scope="col" className="px-3 py-2.5 text-start font-semibold">{lang === 'fa' ? 'دسته' : 'Category'}</th>
                  <th scope="col" className="px-3 py-2.5 text-start font-semibold">{lang === 'fa' ? 'پرسش' : 'Question'}</th>
                  <th scope="col" className="px-3 py-2.5 text-start font-semibold">{lang === 'fa' ? 'وضعیت مورد انتظار' : 'Expected'}</th>
                  <th scope="col" className="px-3 py-2.5 text-start font-semibold">{lang === 'fa' ? 'نتیجه' : 'Result'}</th>
                  <th scope="col" className="px-3 py-2.5 text-end font-semibold">{lang === 'fa' ? 'زمان' : 'Latency'}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E6E8F0]">
                {filteredCases.map((c) => (
                  <tr key={c.id} className="hover:bg-[#F8F9FC]">
                    <td dir="ltr" className="px-3 py-2.5 font-mono text-[11px] font-semibold text-[#5B2CE0]">
                      {c.id}
                    </td>
                    <td className="px-3 py-2.5 font-mono text-[11px] text-[#525D78]">{c.category}</td>
                    <td className="max-w-md px-3 py-2.5 text-[#1A2035]">{c.question}</td>
                    <td dir="ltr" className="px-3 py-2.5 font-mono text-[11px] text-[#525D78]">
                      {c.expected_status}
                    </td>
                    <td className="px-3 py-2.5">
                      {c.passed ? (
                        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700">
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          {lang === 'fa' ? 'قبول' : 'PASS'}
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2.5 py-0.5 text-[11px] font-semibold text-rose-700">
                          <XCircle className="h-3.5 w-3.5" />
                          {lang === 'fa' ? 'رد' : 'FAIL'}
                        </span>
                      )}
                    </td>
                    <td className="px-3 py-2.5 text-end font-mono text-[11px] tabular-nums text-[#64748B]">
                      {toLocaleDigits(c.latency_ms.toFixed(1), lang)} ms
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {/* Standalone Security Battery */}
      {sec && (
        <section className="rounded-2xl border border-[#E6E8F0] bg-white p-5 shadow-xs">
          <div className="mb-3 flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-emerald-600" />
            <h3 className="text-sm font-bold text-[#1A2035]">
              {lang === 'fa' ? 'آزمون مستقل دیوار آتش SQLGlot AST (۱۳ تست)' : 'Standalone SQLGlot AST Security Battery (13 cases)'}
            </h3>
          </div>
          <div className="grid gap-2 md:grid-cols-2">
            {sec.cases.map((s) => (
              <div
                key={s.id}
                className="flex items-center justify-between gap-3 rounded-xl border border-[#E6E8F0] bg-[#F8F9FC] px-3.5 py-2.5 text-xs"
              >
                <div className="min-w-0 flex-1">
                  <div dir="ltr" className="truncate font-mono text-[11px] font-medium text-[#1A2035]">
                    {s.sql}
                  </div>
                  <div className="mt-0.5 font-mono text-[10px] text-[#64748B]">
                    {s.expected_allowed ? 'ALLOWED' : `BLOCKED: ${s.rejection_code}`}
                  </div>
                </div>
                <span className="shrink-0 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-700">
                  {s.passed ? 'PASS' : 'FAIL'}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  )
}
