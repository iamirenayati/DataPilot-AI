import { useEffect, useRef } from 'react'
import { Database, ShieldCheck, BarChart3, Sparkles, X } from 'lucide-react'
import type { Language } from '../types'

interface Props {
  open: boolean
  onClose: () => void
  lang: Language
}

export function QuickTourDialog({ open, onClose, lang }: Props) {
  const dialogRef = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const el = dialogRef.current
    if (!el) return
    if (open && !el.open) {
      el.showModal()
    } else if (!open && el.open) {
      el.close()
    }
  }, [open])

  const steps = lang === 'fa'
    ? [
        {
          icon: Sparkles,
          title: '۱. درک نیت دوزبانه و لایه معنایی',
          body: 'سوال فارسی یا انگلیسی نرمال‌سازی شده و شاخص‌های پارس‌کالا اکسپرس (درآمد خالص، نرخ تاخیر، نرخ مرجوعی، خرید مجدد) از فایل YAML معنایی بازیابی می‌شوند.',
        },
        {
          icon: ShieldCheck,
          title: '۲. دیوار آتش SQLGlot + SQLite فقط‌خواندنی',
          body: 'هر پرس‌وجوی تولیدشده ابتدا از تحلیلگر درخت نحوی (AST) و فهرست سفید ۸ جدول عبور کرده و سپس روی اتصال mode=ro با محدودیت زمان و authorizer اجرا می‌شود.',
        },
        {
          icon: BarChart3,
          title: '۳. نمودار و خلاصه ۱۰۰٪ مستند به خروجی SQL',
          body: 'نوع نمودار بر اساس شکل داده انتخاب شده و تک‌تک اعداد نمودار و پاسخ مدیریتی مستقیماً با سطرهای جدول خروجی راستی‌آزمایی می‌شوند.',
        },
        {
          icon: Database,
          title: '۴. داده مصنوعی قطعی و شفافیت ارزیابی',
          body: '۷۲۰۰ سفارش مصنوعی ۱۲ ماهه تا تاریخ مرجع ۲۰۲۶-۰۳-۳۱ با واحد تومان (IRT). بدون کلید LLM، سیستم در حالت دموی قطعی برچسب‌دار SQL واقعی اجرا می‌کند.',
        },
      ]
    : [
        {
          icon: Sparkles,
          title: '1. Bilingual Intent & Semantic Layer',
          body: 'Persian/English questions are normalized and resolved against ParsKala Express YAML metric definitions (Net Revenue, Delay Rate, Return Rate, Repeat Rate).',
        },
        {
          icon: ShieldCheck,
          title: '2. SQLGlot AST Firewall + Read-Only SQLite',
          body: 'Every SQL query passes AST allowlist checks across the 8 public tables and executes over a mode=ro connection with SQLite authorizer and 2.5s timeout.',
        },
        {
          icon: BarChart3,
          title: '3. 100% SQL-Grounded Charts & Summaries',
          body: 'Chart type is deterministically selected from data shape, and every plotted number and executive bullet is verified against returned SQL rows.',
        },
        {
          icon: Database,
          title: '4. Deterministic Synthetic Warehouse & Honest Eval',
          body: '7,200 synthetic orders across 12 months up to 2026-03-31 in Iranian Toman (IRT). Without an LLM key, Labeled Deterministic Demo Mode executes real SQL.',
        },
      ]

  return (
    <dialog
      ref={dialogRef}
      closedby="any"
      aria-labelledby="quick-tour-title"
      onCancel={onClose}
      onClick={(e) => {
        if (e.target === dialogRef.current) onClose()
      }}
      className="m-auto w-full max-w-2xl rounded-2xl border border-[#E6E8F0] bg-white p-0 text-[#1A2035] shadow-2xl"
    >
      <div className="flex items-center justify-between border-b border-[#E6E8F0] px-6 py-4">
        <div className="flex items-center gap-2.5">
          <span className="inline-flex h-8 w-8 items-center justify-center rounded-xl bg-[#5B2CE0]/10 text-[#5B2CE0]">
            <Sparkles className="h-4 w-4" />
          </span>
          <div>
            <h1 id="quick-tour-title" className="text-base font-bold">
              {lang === 'fa' ? 'نحوه عملکرد DataPilot AI' : 'How DataPilot AI Works'}
            </h1>
            <p className="text-xs text-[#64748B]">
              {lang === 'fa'
                ? 'معماری عامل تحلیلگر داده امن و قابل راستی‌آزمایی'
                : 'Verified agentic BI architecture — from question to grounded SQL'}
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label={lang === 'fa' ? 'بستن' : 'Close'}
          className="rounded-lg p-1.5 text-[#64748B] transition hover:bg-[#F1F5F9] hover:text-[#1A2035]"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="grid gap-3.5 p-6 sm:grid-cols-2">
        {steps.map((step, i) => {
          const Icon = step.icon
          return (
            <div key={i} className="rounded-xl border border-[#E6E8F0] bg-[#F8F9FC] p-4">
              <div className="mb-2 flex items-center gap-2 text-[#5B2CE0]">
                <Icon className="h-4 w-4 shrink-0" />
                <h3 className="text-xs font-bold text-[#1A2035]">{step.title}</h3>
              </div>
              <p className="text-xs leading-relaxed text-[#525D78]">{step.body}</p>
            </div>
          )
        })}
      </div>

      <div className="flex items-center justify-between border-t border-[#E6E8F0] bg-[#F8F9FC] px-6 py-3.5">
        <span className="text-xs text-[#64748B]">
          {lang === 'fa'
            ? 'حالت مهمان فعال است — بدون نیاز به ثبت‌نام'
            : 'Guest mode enabled — zero signup required'}
        </span>
        <button
          type="button"
          autoFocus
          onClick={onClose}
          className="rounded-xl bg-[#5B2CE0] px-4 py-2 text-xs font-semibold text-white transition hover:bg-[#4B21C2]"
        >
          {lang === 'fa' ? 'متوجه شدم' : 'Got it'}
        </button>
      </div>
    </dialog>
  )
}
