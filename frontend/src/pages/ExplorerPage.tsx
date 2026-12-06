import { useEffect, useState } from 'react'
import { BookOpen, Database, Key, Link2, Table2 } from 'lucide-react'
import type { Language, MetricDefinition, SchemaResponse } from '../types'
import { formatNumber } from '../utils/format'

interface Props {
  lang: Language
}

export function ExplorerPage({ lang }: Props) {
  const [schema, setSchema] = useState<SchemaResponse | null>(null)
  const [metrics, setMetrics] = useState<MetricDefinition[]>([])
  const [selectedTable, setSelectedTable] = useState<string>('orders')

  useEffect(() => {
    fetch('/api/explorer/schema')
      .then((r) => r.json())
      .then((d: SchemaResponse) => setSchema(d))
      .catch(() => {})
    fetch('/api/explorer/metrics')
      .then((r) => r.json())
      .then((d) => setMetrics(d.metrics || []))
      .catch(() => {})
  }, [])

  const activeTable = schema?.tables.find((t) => t.name === selectedTable) || schema?.tables[0]

  return (
    <div className="space-y-6">
      {/* Synthetic & Currency Banner */}
      {schema && (
        <section className="rounded-2xl border border-[#5B2CE0]/20 bg-white p-4 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-bold text-[#1A2035]">
                {lang === 'fa'
                  ? `مرجع اسکیما و لایه معنایی — ${schema.company.name_fa}`
                  : `Schema & Semantic Layer — ${schema.company.name_en}`}
              </h2>
              <p className="mt-0.5 text-xs text-[#525D78]">
                {lang === 'fa' ? schema.company.synthetic_notice_fa : schema.company.synthetic_notice_en}
              </p>
            </div>
            <div className="rounded-xl bg-[#F8F9FC] px-3 py-2 text-xs text-[#525D78]">
              {lang === 'fa' ? schema.currency.unit_rule_fa : schema.currency.unit_rule_en}
            </div>
          </div>
        </section>
      )}

      {/* Interactive Schema Explorer */}
      {schema && (
        <section className="grid gap-5 lg:grid-cols-12">
          <div className="space-y-2 rounded-2xl border border-[#E6E8F0] bg-white p-4 shadow-xs lg:col-span-4">
            <div className="mb-2 flex items-center gap-2 text-xs font-bold text-[#1A2035]">
              <Database className="h-4 w-4 text-[#5B2CE0]" />
              <span>{lang === 'fa' ? '۸ جدول مجاز (Allowlisted)' : '8 Allowlisted Business Tables'}</span>
            </div>
            {schema.tables.map((t) => (
              <button
                key={t.name}
                type="button"
                onClick={() => setSelectedTable(t.name)}
                className={`flex w-full items-center justify-between rounded-xl px-3.5 py-2.5 text-start text-xs transition ${
                  activeTable?.name === t.name
                    ? 'bg-[#5B2CE0] text-white shadow-xs'
                    : 'bg-[#F8F9FC] text-[#1A2035] hover:bg-[#EEF0F6]'
                }`}
              >
                <span className="font-mono font-semibold">{t.name}</span>
                <span
                  className={`rounded-full px-2 py-0.5 text-[10px] font-bold tabular-nums ${
                    activeTable?.name === t.name ? 'bg-white/20 text-white' : 'bg-white text-[#525D78]'
                  }`}
                >
                  {formatNumber(t.row_count, lang)} {lang === 'fa' ? 'سطر' : 'rows'}
                </span>
              </button>
            ))}
          </div>

          {activeTable && (
            <div className="space-y-4 rounded-2xl border border-[#E6E8F0] bg-white p-5 shadow-xs lg:col-span-8">
              <div className="flex flex-wrap items-start justify-between gap-2 border-b border-[#E6E8F0] pb-3">
                <div>
                  <div className="flex items-center gap-2">
                    <Table2 className="h-4 w-4 text-[#5B2CE0]" />
                    <h3 dir="ltr" className="font-mono text-base font-bold text-[#1A2035]">
                      {activeTable.name}
                    </h3>
                  </div>
                  <p className="mt-1 text-xs text-[#525D78]">
                    {lang === 'fa' ? activeTable.description_fa : activeTable.description_en}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2 text-[11px]">
                  <span className="inline-flex items-center gap-1 rounded-lg bg-[#F8F9FC] px-2.5 py-1 font-mono text-[#1A2035]">
                    <Key className="h-3 w-3 text-[#5B2CE0]" /> PK: {activeTable.primary_key}
                  </span>
                  {activeTable.foreign_keys.length > 0 && (
                    <span className="inline-flex items-center gap-1 rounded-lg bg-[#F8F9FC] px-2.5 py-1 font-mono text-[#525D78]">
                      <Link2 className="h-3 w-3 text-sky-600" /> {activeTable.foreign_keys.join(' | ')}
                    </span>
                  )}
                </div>
              </div>

              {/* Columns & Enums */}
              <div className="grid gap-2 sm:grid-cols-2">
                {activeTable.columns.map((c) => (
                  <div key={c.name} className="flex items-center justify-between rounded-xl border border-[#E6E8F0] bg-[#F8F9FC] px-3 py-2 text-xs">
                    <span dir="ltr" className="font-mono font-semibold text-[#1A2035]">
                      {c.name}
                    </span>
                    <span dir="ltr" className="font-mono text-[11px] text-[#64748B]">
                      {c.type}
                    </span>
                  </div>
                ))}
              </div>

              {Object.keys(activeTable.enums).length > 0 && (
                <div className="rounded-xl border border-[#E6E8F0] bg-[#F8F9FC] p-3">
                  <p className="mb-1.5 text-[11px] font-bold text-[#525D78]">
                    {lang === 'fa' ? 'مقادیر مجاز (Representative Values):' : 'Permitted Enum Values:'}
                  </p>
                  <div className="space-y-1">
                    {Object.entries(activeTable.enums).map(([col, vals]) => (
                      <div key={col} dir="ltr" className="font-mono text-[11px] text-[#1A2035]">
                        <span className="font-bold text-[#5B2CE0]">{col}:</span> {vals.join(', ')}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Sample 5 Synthetic Records */}
              <div>
                <h4 className="mb-2 text-xs font-bold text-[#1A2035]">
                  {lang === 'fa' ? 'نمونه ۵ رکورد مصنوعی واقعی از SQLite:' : 'Sample Synthetic Records (5 rows):'}
                </h4>
                <div
                  tabIndex={0}
                  role="region"
                  aria-label={lang === 'fa' ? 'نمونه رکوردهای جدول' : 'Sample table records'}
                  className="table-scroll rounded-xl border border-[#E6E8F0]"
                >
                  <table className="w-full border-collapse text-start text-xs">
                    <thead className="bg-[#F8F9FC] text-[#525D78]">
                      <tr>
                        {activeTable.sample_columns.map((col) => (
                          <th key={col} scope="col" className="border-b border-[#E6E8F0] px-3 py-2 text-start font-mono text-[11px]">
                            {col}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#E6E8F0]">
                      {activeTable.sample_rows.map((row, idx) => (
                        <tr key={idx} className="hover:bg-[#F8F9FC]">
                          {row.map((cell, ci) => (
                            <td key={ci} className="whitespace-nowrap px-3 py-2 tabular-nums text-[#1A2035]">
                              {String(cell ?? '—')}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}
        </section>
      )}

      {/* Semantic Layer Definitions */}
      <section className="space-y-3">
        <div className="flex items-center gap-2">
          <BookOpen className="h-4 w-4 text-[#5B2CE0]" />
          <h3 className="text-sm font-bold text-[#1A2035]">
            {lang === 'fa' ? 'تعاریف رسمی شاخص‌های کسب‌وکار (Semantic Layer)' : 'Business Semantic Metric Definitions'}
          </h3>
        </div>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {metrics.map((m) => (
            <div key={m.id} className="flex flex-col justify-between rounded-2xl border border-[#E6E8F0] bg-white p-4 shadow-xs">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <h4 className="text-sm font-bold text-[#1A2035]">{lang === 'fa' ? m.name_fa : m.name_en}</h4>
                  <span className="rounded-full bg-[#5B2CE0]/10 px-2.5 py-0.5 font-mono text-[11px] font-bold text-[#5B2CE0]">
                    {m.unit}
                  </span>
                </div>
                <p className="mt-2 text-xs leading-relaxed text-[#525D78]">
                  {lang === 'fa' ? m.formula_fa : m.formula_en}
                </p>
                <pre dir="ltr" className="mt-2.5 overflow-x-auto rounded-lg bg-[#0F172A] p-2.5 font-mono text-[11px] text-slate-100">
                  {m.sql_expression}
                </pre>
              </div>
              <div className="mt-3 border-t border-[#E6E8F0] pt-2.5 text-[11px] text-[#64748B]">
                <span className="font-semibold text-[#1A2035]">
                  {lang === 'fa' ? 'مترادف‌ها: ' : 'Synonyms: '}
                </span>
                {(lang === 'fa' ? m.synonyms_fa : m.synonyms_en).join(' · ')}
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
