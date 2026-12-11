
import type { Currency } from '../api/portfolio'

export function formatCurrency(
  value: number | null | undefined,
  currency: Currency = 'INR'
): string {

  if (
    value === null ||
    value === undefined ||
    !Number.isFinite(value)
  ) {
    return 'N/A'
  }

  return new Intl.NumberFormat(
    currency === 'INR' ? 'en-IN' : 'en-US',
    {
      style: 'currency',
      currency,
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    }
  ).format(value)
}

export function formatPercent(
  value: number | null | undefined,
  signed = false
): string {

  if (
    value === null ||
    value === undefined ||
    !Number.isFinite(value)
  ) {
    return 'N/A'
  }

  const prefix = signed && value > 0 ? '+' : ''

  return `${prefix}${value.toFixed(2)}%`
}

export function formatQuantity(
  value: number
): string {

  return new Intl.NumberFormat('en-IN', {
    maximumFractionDigits: 6
  }).format(value)
}

export function formatDate(
  value: string | null | undefined
): string {

  if (!value) {
    return 'N/A'
  }

  const parsed = new Date(value)

  if (Number.isNaN(parsed.getTime())) {
    return value
  }

  return parsed.toLocaleDateString('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC'
  })
}

export function getProfitColor(
  value: number | null | undefined
): string {

  if (value === null || value === undefined) {
    return 'text-slate-400'
  }

  if (value > 0) {
    return 'text-emerald-400'
  }

  if (value < 0) {
    return 'text-red-400'
  }

  return 'text-slate-300'
}

export function getTodayDate(): string {

  const now = new Date()

  const year = now.getFullYear()

  const month = String(
    now.getMonth() + 1
  ).padStart(2, '0')

  const day = String(
    now.getDate()
  ).padStart(2, '0')

  return `${year}-${month}-${day}`
}
