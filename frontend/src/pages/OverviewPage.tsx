import { useEffect, useState } from 'react'
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  AlertTriangle,
  ArrowUpRight,
  Calendar,
  Filter,
  Package,
  Repeat,
  RotateCcw,
  ShoppingBag,
  Sparkles,
  TrendingUp,
} from 'lucide-react'
import type { Language, OverviewResponse } from '../types'
import { formatNumber, formatPercent, formatToman, toLocaleDigits } from '../utils/format'

interface Props {
  lang: Language
  onAskAI: (question: string) => void
}

type DatePreset = 'all_12m' | 'last_6m' | 'q4' | 'last_1m'

const PRESET_RANGES: Record<DatePreset, { start: string; end: string; label_en: string; label_fa: string }> = {
  all_12m: { start: '2025-04-01', end: '2026-03-31', label_en: 'All 12 Months', label_fa: 'کل ۱۲ ماه' },
  last_6m: { start: '2025-10-01', end: '2026-03-31', label_en: 'Last 6 Months', label_fa: '۶ ماه اخیر' },
  q4: { start: '2026-01-01', end: '2026-03-31', label_en: 'Q4 (Jan–Mar 2026)', label_fa: 'فصل زمستان (Q4)' },
  last_1m: { start: '2026-03-01', end: '2026-03-31', label_en: 'Last Month (Mar 2026)', label_fa: 'ماه گذشته (۲۰۲۶-۰۳)' },
}

const CAT_COLORS = ['#5B2CE0', '#7A74F6', '#0EA5E9', '#10B981', '#F59E0B', '#EC4899']

export function OverviewPage({ lang, onAskAI }: Props) {
  const [preset, setPreset] = useState<DatePreset>('all_12m')
  const [category, setCategory] = useState<string>('all')
  const [zone, setZone] = useState<string>('all')
  const [data, setData] = useState<OverviewResponse | null>(null)
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    const range = PRESET_RANGES[preset]
    const params = new URLSearchParams({
      start_date: range.start,
      end_date: range.end,
      category,
      zone,
    })
    setLoading(true)
    setError(null)
    fetch(`/api/overview?${params.toString()}`, { signal: controller.signal })
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        return res.json() as Promise<OverviewResponse>
      })
      .then((json) => setData(json))
      .catch((err) => {
        if (err.name !== 'AbortError') {
          setError(lang === 'fa' ? 'خطا در دریافت داده‌های نمای کلی.' : 'Failed to load overview metrics.')
        }
      })
      .finally(() => setLoading(false))
    return () => controller.abort()
  }, [preset, category, zone, lang])

  const resetFilters = () => {
    setPreset('all_12m')
    setCategory('all')
    setZone('all')
  }

  const kpis = data?.kpis

  const kpiCards = kpis
    ? [
        {
          label: lang === 'fa' ? 'درآمد خالص' : 'Net Revenue',
          value: formatToman(kpis.net_revenue_toman, lang, true),
          sub: formatToman(kpis.net_revenue_toman, lang, false),
          icon: TrendingUp,
          accent: 'text-[#5B2CE0] bg-[#5B2CE0]/10',
        },
        {
          label: lang === 'fa' ? 'سفارش‌های غیرلغوشده' : 'Active Orders',
          value: formatNumber(kpis.total_orders, lang),
          sub: lang === 'fa' ? `${formatNumber(kpis.delivered_orders, lang)} تحویل‌شده` : `${formatNumber(kpis.delivered_orders, lang)} delivered`,
          icon: ShoppingBag,
          accent: 'text-sky-600 bg-sky-50',
        },
        {
          label: lang === 'fa' ? 'میانگین مبلغ سفارش (AOV)' : 'Average Order Value',
          value: formatToman(kpis.avg_order_value_toman, lang, true),
          sub: formatToman(kpis.avg_order_value_toman, lang, false),
          icon: Package,
          accent: 'text-indigo-600 bg-indigo-50',
        },
        {
          label: lang === 'fa' ? 'نرخ تاخیر ارسال' : 'Delivery Delay Rate',
          value: formatPercent(kpis.delay_rate_pct, lang),
          sub: lang === 'fa' ? 'نسبت به تعهد SLA' : 'Delivered orders > SLA',
          icon: AlertTriangle,
          accent: 'text-amber-600 bg-amber-50',
        },
        {
          label: lang === 'fa' ? 'نرخ مرجوعی سفارش' : 'Order Return Rate',
          value: formatPercent(kpis.return_rate_pct, lang),
          sub: lang === 'fa' ? 'از کل سفارش‌های غیرلغوشده' : 'Share of non-cancelled orders',
          icon: RotateCcw,
          accent: 'text-rose-600 bg-rose-50',
        },
        {
          label: lang === 'fa' ? 'نرخ خرید مجدد' : 'Repeat Purchase Rate',
          value: formatPercent(kpis.repeat_rate_pct, lang),
          sub: lang === 'fa' ? 'مشتریان با ≥ ۲ سفارش' : 'Customers with >= 2 orders',
          icon: Repeat,
          accent: 'text-emerald-600 bg-emerald-50',
        },
      ]
    : []

  return (
    <div className="space-y-6">
      {/* Filter Toolbar */}
      <section className="rounded-2xl border border-[#E6E8F0] bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#525D78]">
              <Calendar className="h-4 w-4 text-[#5B2CE0]" />
              {lang === 'fa' ? 'بازه زمانی:' : 'Timeframe:'}
            </span>
            {(Object.keys(PRESET_RANGES) as DatePreset[]).map((key) => (
              <button
                key={key}
                type="button"
                onClick={() => setPreset(key)}
                className={`rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                  preset === key
                    ? 'bg-[#5B2CE0] text-white shadow-xs'
                    : 'bg-[#F8F9FC] text-[#525D78] hover:bg-[#EEF0F6] hover:text-[#1A2035]'
                }`}
              >
                {lang === 'fa' ? PRESET_RANGES[key].label_fa : PRESET_RANGES[key].label_en}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#525D78]">
              <Filter className="h-3.5 w-3.5 text-[#5B2CE0]" />
            </span>

            <select
              aria-label={lang === 'fa' ? 'فیلتر دسته‌بندی' : 'Filter by category'}
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="rounded-xl border border-[#E6E8F0] bg-[#F8F9FC] px-3 py-1.5 text-xs font-medium text-[#1A2035] focus:border-[#5B2CE0] focus:outline-none"
            >
              <option value="all">{lang === 'fa' ? 'همه دسته‌بندی‌ها' : 'All Categories'}</option>
              {data?.filter_options.categories.map((c) => (
                <option key={c.category_code} value={c.category_code}>
                  {lang === 'fa' ? c.category_fa : c.category_en}
                </option>
              ))}
            </select>

            <select
              aria-label={lang === 'fa' ? 'فیلتر منطقه' : 'Filter by delivery zone'}
              value={zone}
              onChange={(e) => setZone(e.target.value)}
              className="rounded-xl border border-[#E6E8F0] bg-[#F8F9FC] px-3 py-1.5 text-xs font-medium text-[#1A2035] focus:border-[#5B2CE0] focus:outline-none"
            >
              <option value="all">{lang === 'fa' ? 'همه مناطق ارسال' : 'All Delivery Zones'}</option>
              {data?.filter_options.zones.map((z) => (
                <option key={z.zone_code} value={z.zone_code}>
                  {lang === 'fa' ? z.zone_name_fa : z.zone_name_en}
                </option>
              ))}
            </select>

            {(preset !== 'all_12m' || category !== 'all' || zone !== 'all') && (
              <button
                type="button"
                onClick={resetFilters}
                className="rounded-xl border border-[#E6E8F0] px-2.5 py-1.5 text-xs font-medium text-[#64748B] transition hover:bg-[#F1F5F9] hover:text-[#1A2035]"
              >
                {lang === 'fa' ? 'بازنشانی فیلتر' : 'Reset'}
              </button>
            )}
          </div>
        </div>
      </section>

      {error && (
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">{error}</div>
      )}

      {/* KPI Grid */}
      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        {loading && !data
          ? Array.from({ length: 6 }).map((_, idx) => (
              <div key={idx} className="h-28 animate-pulse rounded-2xl border border-[#E6E8F0] bg-white p-4" />
            ))
          : kpiCards.map((card, idx) => {
              const Icon = card.icon
              return (
                <div
                  key={idx}
                  className="rounded-2xl border border-[#E6E8F0] bg-white p-4 shadow-xs transition hover:border-[#5B2CE0]/35"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-[#525D78]">{card.label}</span>
                    <span className={`inline-flex h-8 w-8 items-center justify-center rounded-xl ${card.accent}`}>
                      <Icon className="h-4 w-4" />
                    </span>
                  </div>
                  <p className="mt-2.5 text-lg font-extrabold tracking-tight tabular-nums text-[#1A2035]">
                    {card.value}
                  </p>
                  <p className="mt-1 truncate text-[11px] tabular-nums text-[#64748B]">{card.sub}</p>
                </div>
              )
            })}
      </section>

      {/* Main Charts Row */}
      {data && (
        <section className="grid gap-5 lg:grid-cols-12">
          {/* Monthly Revenue Trend */}
          <div className="rounded-2xl border border-[#E6E8F0] bg-white p-5 shadow-xs lg:col-span-7">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-bold text-[#1A2035]">
                  {lang === 'fa' ? 'روند ماهانه درآمد خالص (تومان)' : 'Monthly Net Revenue Trend (IRT)'}
                </h3>
                <p className="text-xs text-[#64748B]">
                  {lang === 'fa'
                    ? 'محاسبه‌شده با کسر مرجوعی‌های تاییدشده از SQL زنده'
                    : 'Live SQLite aggregation deducting approved refunds'}
                </p>
              </div>
              <button
                type="button"
                onClick={() =>
                  onAskAI(
                    lang === 'fa'
                      ? 'کدام دسته‌بندی‌ها بیشترین سهم را در افت ماهانه فروش داشتند؟'
                      : 'Which categories contributed most to the monthly decline?'
                  )
                }
                className="inline-flex items-center gap-1 rounded-xl bg-[#5B2CE0]/8 px-3 py-1.5 text-xs font-semibold text-[#5B2CE0] transition hover:bg-[#5B2CE0]/15"
              >
                <Sparkles className="h-3.5 w-3.5" />
                {lang === 'fa' ? 'تحلیل افت ماه آخر با هوش مصنوعی' : 'Analyze last-month dip'}
              </button>
            </div>

            <div dir="ltr" className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data.monthly_trend} margin={{ top: 8, right: 16, left: 6, bottom: 8 }}>
                  <defs>
                    <linearGradient id="revGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#5B2CE0" stopOpacity={0.28} />
                      <stop offset="95%" stopColor="#5B2CE0" stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E6E8F0" />
                  <XAxis dataKey="month" tick={{ fontSize: 11, fill: '#525D78' }} />
                  <YAxis
                    tickFormatter={(v) => `${(Number(v) / 1e9).toFixed(1)}B`}
                    tick={{ fontSize: 11, fill: '#525D78' }}
                    width={54}
                  />
                  <Tooltip
                    formatter={(val: unknown) => [formatToman(Number(val), lang), lang === 'fa' ? 'درآمد خالص' : 'Net Revenue']}
                  />
                  <Area
                    type="monotone"
                    dataKey="net_revenue_toman"
                    stroke="#5B2CE0"
                    strokeWidth={2.5}
                    fill="url(#revGrad)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Category Revenue & Return Rate */}
          <div className="rounded-2xl border border-[#E6E8F0] bg-white p-5 shadow-xs lg:col-span-5">
            <div className="mb-4 flex items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-bold text-[#1A2035]">
                  {lang === 'fa' ? 'فروش و نرخ مرجوعی دسته‌بندی‌ها' : 'Category Revenue & Return Rate'}
                </h3>
                <p className="text-xs text-[#64748B]">
                  {lang === 'fa' ? 'واحد فروش: تومان' : 'Line revenue in IRT'}
                </p>
              </div>
              <button
                type="button"
                onClick={() =>
                  onAskAI(lang === 'fa' ? 'نرخ مرجوعی در هر دسته‌بندی چقدر است؟' : 'Which products are returned most frequently?')
                }
                className="inline-flex items-center gap-1 text-xs font-semibold text-[#5B2CE0] hover:underline"
              >
                {lang === 'fa' ? 'تحلیل مرجوعی' : 'Ask AI'}
                <ArrowUpRight className="h-3.5 w-3.5" />
              </button>
            </div>

            <div dir="ltr" className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={data.categories}
                  layout="vertical"
                  margin={{ top: 4, right: 16, left: 10, bottom: 4 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#E6E8F0" />
                  <XAxis
                    type="number"
                    tickFormatter={(v) => `${(Number(v) / 1e9).toFixed(1)}B`}
                    tick={{ fontSize: 11, fill: '#525D78' }}
                  />
                  <YAxis
                    type="category"
                    dataKey={lang === 'fa' ? 'category_fa' : 'category_en'}
                    width={120}
                    tick={{ fontSize: 11, fill: '#1A2035' }}
                  />
                  <Tooltip
                    formatter={(val: unknown) => [formatToman(Number(val), lang), lang === 'fa' ? 'فروش' : 'Revenue']}
                  />
                  <Bar dataKey="revenue_toman" radius={[0, 6, 6, 0]}>
                    {data.categories.map((_, idx) => (
                      <Cell key={idx} fill={CAT_COLORS[idx % CAT_COLORS.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </section>
      )}

      {/* Logistics Delay + Top Returns Row */}
      {data && (
        <section className="grid gap-5 lg:grid-cols-12">
          {/* Delivery Zone SLA Delay Rate */}
          <div className="rounded-2xl border border-[#E6E8F0] bg-white p-5 shadow-xs lg:col-span-6">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-bold text-[#1A2035]">
                  {lang === 'fa' ? 'نرخ تاخیر ارسال در مناطق کشور (%)' : 'Delivery Delay Rate by Zone (%)'}
                </h3>
                <p className="text-xs text-[#64748B]">
                  {lang === 'fa' ? 'مقایسه نرخ تاخیر SLA و حجم مرسوله‌ها' : 'SLA breach rate across delivered orders'}
                </p>
              </div>
              <button
                type="button"
                onClick={() =>
                  onAskAI(
                    lang === 'fa'
                      ? 'کدوم منطقه بیشترین تاخیر در ارسال سفارش رو داشته؟'
                      : 'Which delivery zones have the highest delay rate?'
                  )
                }
                className="inline-flex items-center gap-1 rounded-xl bg-[#5B2CE0]/8 px-3 py-1.5 text-xs font-semibold text-[#5B2CE0] transition hover:bg-[#5B2CE0]/15"
              >
                <Sparkles className="h-3.5 w-3.5" />
                {lang === 'fa' ? 'بررسی عمیق‌تر' : 'Inspect Zones'}
              </button>
            </div>

            <div dir="ltr" className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.zones} margin={{ top: 8, right: 12, left: 4, bottom: 16 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E6E8F0" />
                  <XAxis dataKey={lang === 'fa' ? 'zone_name_fa' : 'zone_name_en'} tick={{ fontSize: 10, fill: '#525D78' }} />
                  <YAxis tickFormatter={(v) => `${v}%`} tick={{ fontSize: 11, fill: '#525D78' }} width={44} />
                  <Legend />
                  <Tooltip
                    formatter={(val: unknown) => [formatPercent(Number(val), lang), lang === 'fa' ? 'نرخ تاخیر' : 'Delay Rate']}
                  />
                  <Bar
                    dataKey="delay_rate_pct"
                    name={lang === 'fa' ? 'نرخ تاخیر (٪)' : 'Delay Rate (%)'}
                    fill="#7A74F6"
                    radius={[6, 6, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Top Returned Products Table */}
          <div className="rounded-2xl border border-[#E6E8F0] bg-white p-5 shadow-xs lg:col-span-6">
            <div className="mb-3 flex items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-bold text-[#1A2035]">
                  {lang === 'fa' ? 'کالاهای دارای بیشترین مرجوعی' : 'Top Returned Products'}
                </h3>
                <p className="text-xs text-[#64748B]">
                  {lang === 'fa' ? 'فهرست واقعی بر اساس جدول returns' : 'Live SQL ranking from returns table'}
                </p>
              </div>
              <span className="rounded-full bg-[#F8F9FC] px-2.5 py-1 text-[11px] font-semibold text-[#525D78]">
                {toLocaleDigits(data.top_returned_products.length, lang)} {lang === 'fa' ? 'کالا' : 'items'}
              </span>
            </div>

            <div
              tabIndex={0}
              role="region"
              aria-label={lang === 'fa' ? 'جدول کالاهای مرجوعی' : 'Top returned products table'}
              className="table-scroll rounded-xl border border-[#E6E8F0]"
            >
              <table className="w-full border-collapse text-start text-xs">
                <thead className="bg-[#F8F9FC] text-[#525D78]">
                  <tr>
                    <th scope="col" className="px-3 py-2.5 text-start font-semibold">
                      {lang === 'fa' ? 'کالا' : 'Product'}
                    </th>
                    <th scope="col" className="px-3 py-2.5 text-start font-semibold">
                      {lang === 'fa' ? 'دسته' : 'Category'}
                    </th>
                    <th scope="col" className="px-3 py-2.5 text-end font-semibold">
                      {lang === 'fa' ? 'تعداد' : 'Returns'}
                    </th>
                    <th scope="col" className="px-3 py-2.5 text-end font-semibold">
                      {lang === 'fa' ? 'مبلغ بازپرداخت' : 'Refunded'}
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E6E8F0]">
                  {data.top_returned_products.map((item) => (
                    <tr key={item.sku} className="hover:bg-[#F8F9FC]">
                      <td className="px-3 py-2.5 font-medium text-[#1A2035]">
                        <div>{lang === 'fa' ? item.product_name_fa : item.product_name_en}</div>
                        <div dir="ltr" className="font-mono text-[10px] text-[#64748B]">
                          {item.sku}
                        </div>
                      </td>
                      <td className="px-3 py-2.5 text-[#525D78]">
                        {lang === 'fa' ? item.category_fa : item.category_en}
                      </td>
                      <td className="px-3 py-2.5 text-end font-bold tabular-nums text-rose-600">
                        {formatNumber(item.return_count, lang)}
                      </td>
                      <td className="px-3 py-2.5 text-end tabular-nums text-[#1A2035]">
                        {formatToman(item.refund_toman, lang, true)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </section>
      )}
    </div>
  )
}
