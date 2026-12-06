import type { Language } from '../types'

const PERSIAN_DIGITS = ['۰', '۱', '۲', '۳', '۴', '۵', '۶', '۷', '۸', '۹']

export function toLocaleDigits(input: string | number, lang: Language): string {
  const s = String(input)
  if (lang !== 'fa') return s
  return s.replace(/\d/g, (d) => PERSIAN_DIGITS[Number(d)])
}

export function formatNumber(n: number, lang: Language): string {
  if (!Number.isFinite(n)) return '0'
  const formatted = new Intl.NumberFormat('en-US', {
    maximumFractionDigits: Number.isInteger(n) ? 0 : 2,
  }).format(n)
  return toLocaleDigits(formatted, lang)
}

export function formatToman(amount: number, lang: Language, compact = false): string {
  if (!Number.isFinite(amount)) return lang === 'fa' ? '۰ تومان' : '0 IRT'
  if (compact) {
    if (Math.abs(amount) >= 1_000_000_000) {
      const val = (amount / 1_000_000_000).toFixed(2)
      return lang === 'fa' ? `${toLocaleDigits(val, 'fa')} میلیارد تومان` : `${val}B IRT`
    }
    if (Math.abs(amount) >= 1_000_000) {
      const val = (amount / 1_000_000).toFixed(1)
      return lang === 'fa' ? `${toLocaleDigits(val, 'fa')} میلیون تومان` : `${val}M IRT`
    }
  }
  const s = formatNumber(Math.round(amount), lang)
  return lang === 'fa' ? `${s} تومان` : `${s} IRT`
}

export function formatPercent(val: number, lang: Language): string {
  const num = Number.isFinite(val) ? val.toFixed(2).replace(/\.00$/, '') : '0'
  return lang === 'fa' ? `${toLocaleDigits(num, 'fa')}٪` : `${num}%`
}
