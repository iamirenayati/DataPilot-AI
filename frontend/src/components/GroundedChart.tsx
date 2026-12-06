import { useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { CheckCircle2, BarChart3, LineChart as LineIcon, PieChart as PieIcon } from 'lucide-react'
import type { ChartSpec, Language } from '../types'
import { formatNumber, formatPercent, formatToman, toLocaleDigits } from '../utils/format'

interface Props {
  chart: ChartSpec
  lang: Language
}

const COLORS = ['#5B2CE0', '#7A74F6', '#0EA5E9', '#10B981', '#F59E0B', '#EC4899', '#6366F1', '#14B8A6']

export function GroundedChart({ chart, lang }: Props) {
  const [overrideType, setOverrideType] = useState<'line' | 'bar' | 'donut' | null>(null)
  const activeType = overrideType ?? chart.chart_type

  if (!chart.data.length || chart.chart_type === 'kpi') {
    return null
  }

  const rawXKey = chart.x_key || Object.keys(chart.data[0])[0]
  // Prefer localized label column when available in result rows (e.g. zone_name_fa vs zone_name_en)
  const localizedXKey =
    lang === 'fa' && rawXKey.endsWith('_en') && rawXKey.replace(/_en$/, '_fa') in chart.data[0]
      ? rawXKey.replace(/_en$/, '_fa')
      : rawXKey

  const primarySeries = chart.series[0]
  const formatVal = (v: unknown, unit: string) => {
    const num = Number(v)
    if (!Number.isFinite(num)) return String(v ?? '')
    if (unit === 'IRT') return formatToman(num, lang, true)
    if (unit === '%') return formatPercent(num, lang)
    return formatNumber(num, lang)
  }

  const axisTickFmt = (v: unknown) => {
    const num = Number(v)
    if (!Number.isFinite(num)) return toLocaleDigits(String(v ?? ''), lang)
    if (primarySeries?.unit === 'IRT') {
      if (Math.abs(num) >= 1_000_000_000) return `${toLocaleDigits((num / 1e9).toFixed(1), lang)}B`
      if (Math.abs(num) >= 1_000_000) return `${toLocaleDigits((num / 1e6).toFixed(0), lang)}M`
    }
    return formatNumber(num, lang)
  }

  const tooltipContent = ({ active, payload, label }: { active?: boolean; payload?: Array<{ name?: string; value?: unknown; color?: string; dataKey?: string }>; label?: unknown }) => {
    if (!active || !payload?.length) return null
    return (
      <div
        dir={lang === 'fa' ? 'rtl' : 'ltr'}
        className="rounded-xl border border-[#E6E8F0] bg-white/95 px-3.5 py-2.5 text-xs shadow-lg backdrop-blur"
      >
        <p className="mb-1.5 font-semibold text-[#1A2035]">{toLocaleDigits(String(label ?? ''), lang)}</p>
        <div className="space-y-1">
          {payload.map((entry, i) => {
            const sMeta = chart.series.find((s) => s.key === entry.dataKey) || primarySeries
            return (
              <div key={i} className="flex items-center justify-between gap-4">
                <span className="flex items-center gap-1.5 text-[#525D78]">
                  <span className="h-2 w-2 rounded-full" style={{ backgroundColor: entry.color || COLORS[i] }} />
                  {lang === 'fa' ? sMeta?.label_fa : sMeta?.label_en}
                </span>
                <span className="font-semibold tabular-nums text-[#1A2035]">
                  {formatVal(entry.value, sMeta?.unit || chart.unit)}
                </span>
              </div>
            )
          })}
        </div>
      </div>
    )
  }

  const canToggle = chart.series.length === 1

  return (
    <div className="rounded-2xl border border-[#E6E8F0] bg-white p-4 shadow-xs">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h4 className="text-sm font-bold text-[#1A2035]">
            {lang === 'fa' ? chart.title_fa : chart.title_en}
          </h4>
          <p className="mt-0.5 text-[11px] text-[#64748B]">
            {lang === 'fa' ? chart.grounding_note_fa : chart.grounding_note_en}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-700 ring-1 ring-emerald-200">
            <CheckCircle2 className="h-3.5 w-3.5" />
            {lang === 'fa' ? '۱۰۰٪ مستند به SQL' : '100% SQL-Grounded'}
          </span>

          {canToggle && (
            <div className="inline-flex rounded-lg border border-[#E6E8F0] bg-[#F8F9FC] p-0.5">
              <button
                type="button"
                onClick={() => setOverrideType('bar')}
                title={lang === 'fa' ? 'نمودار میله‌ای' : 'Bar chart'}
                className={`rounded-md p-1.5 transition ${activeType === 'bar' || activeType === 'row' ? 'bg-white text-[#5B2CE0] shadow-xs' : 'text-[#64748B] hover:text-[#1A2035]'}`}
              >
                <BarChart3 className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={() => setOverrideType('line')}
                title={lang === 'fa' ? 'نمودار خطی' : 'Line chart'}
                className={`rounded-md p-1.5 transition ${activeType === 'line' ? 'bg-white text-[#5B2CE0] shadow-xs' : 'text-[#64748B] hover:text-[#1A2035]'}`}
              >
                <LineIcon className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={() => setOverrideType('donut')}
                title={lang === 'fa' ? 'نمودار حلقه‌ای' : 'Donut chart'}
                className={`rounded-md p-1.5 transition ${activeType === 'donut' ? 'bg-white text-[#5B2CE0] shadow-xs' : 'text-[#64748B] hover:text-[#1A2035]'}`}
              >
                <PieIcon className="h-3.5 w-3.5" />
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Render SVG charts in LTR container to prevent Recharts axis inversion in RTL pages */}
      <div dir="ltr" className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          {activeType === 'line' ? (
            <LineChart data={chart.data} margin={{ top: 10, right: 18, left: 10, bottom: 12 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E6E8F0" />
              <XAxis dataKey={localizedXKey} tick={{ fontSize: 11, fill: '#525D78' }} />
              <YAxis tickFormatter={axisTickFmt} tick={{ fontSize: 11, fill: '#525D78' }} width={64} />
              <Tooltip content={tooltipContent as never} />
              {chart.series.length > 1 && <Legend />}
              {chart.series.map((s) => (
                <Line
                  key={s.key}
                  type="monotone"
                  dataKey={s.key}
                  name={lang === 'fa' ? s.label_fa : s.label_en}
                  stroke={s.color}
                  strokeWidth={2.5}
                  dot={{ r: 4, fill: s.color }}
                  activeDot={{ r: 6 }}
                />
              ))}
            </LineChart>
          ) : activeType === 'donut' && primarySeries ? (
            <PieChart>
              <Tooltip content={tooltipContent as never} />
              <Legend />
              <Pie
                data={chart.data}
                dataKey={primarySeries.key}
                nameKey={localizedXKey}
                cx="50%"
                cy="50%"
                innerRadius={56}
                outerRadius={96}
                paddingAngle={2}
              >
                {chart.data.map((_, idx) => (
                  <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                ))}
              </Pie>
            </PieChart>
          ) : activeType === 'row' && primarySeries ? (
            <BarChart data={chart.data} layout="vertical" margin={{ top: 6, right: 24, left: 16, bottom: 6 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E6E8F0" />
              <XAxis type="number" tickFormatter={axisTickFmt} tick={{ fontSize: 11, fill: '#525D78' }} />
              <YAxis
                type="category"
                dataKey={localizedXKey}
                width={145}
                tick={{ fontSize: 11, fill: '#1A2035' }}
              />
              <Tooltip content={tooltipContent as never} />
              <Bar dataKey={primarySeries.key} name={lang === 'fa' ? primarySeries.label_fa : primarySeries.label_en} radius={[0, 6, 6, 0]}>
                {chart.data.map((_, idx) => (
                  <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          ) : (
            <BarChart data={chart.data} margin={{ top: 10, right: 18, left: 10, bottom: 16 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E6E8F0" />
              <XAxis dataKey={localizedXKey} tick={{ fontSize: 11, fill: '#525D78' }} />
              <YAxis tickFormatter={axisTickFmt} tick={{ fontSize: 11, fill: '#525D78' }} width={64} />
              <Tooltip content={tooltipContent as never} />
              {chart.series.length > 1 && <Legend />}
              {chart.series.map((s) => (
                <Bar
                  key={s.key}
                  dataKey={s.key}
                  name={lang === 'fa' ? s.label_fa : s.label_en}
                  fill={s.color}
                  radius={[6, 6, 0, 0]}
                />
              ))}
            </BarChart>
          )}
        </ResponsiveContainer>
      </div>
    </div>
  )
}
