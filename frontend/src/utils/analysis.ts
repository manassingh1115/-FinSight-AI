
export interface Metric {
  key: string
  label: string
  value: unknown
}

export function formatLabel(key: string): string {

  return key
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (letter) => letter.toUpperCase())
    .replace(/\b(Rsi|Macd|Ema|Sma|Adx|Atr|Obv|Mfi|Roc|Vwap|Roe|Roa|Eps)\b/g,
      (word) => word.toUpperCase())
}

export function formatValue(value: unknown): string {

  if (value === null || value === undefined) {
    return 'N/A'
  }

  if (typeof value === 'number') {
    return Number.isFinite(value)
      ? value.toLocaleString('en-IN', {
          maximumFractionDigits: 4,
        })
      : 'N/A'
  }

  if (typeof value === 'boolean') {
    return value ? 'Yes' : 'No'
  }

  if (Array.isArray(value)) {
    return value.map(formatValue).join(', ')
  }

  if (typeof value === 'object') {
    return JSON.stringify(value)
  }

  return String(value)
}

export function flattenMetrics(
  data: unknown,
  prefix = ''
): Metric[] {

  if (
    data === null ||
    typeof data !== 'object' ||
    Array.isArray(data)
  ) {
    return []
  }

  return Object.entries(data).flatMap(([key, value]) => {

    const fullKey = prefix
      ? `${prefix}.${key}`
      : key

    if (
      value !== null &&
      typeof value === 'object' &&
      !Array.isArray(value)
    ) {
      return flattenMetrics(value, fullKey)
    }

    return [{
      key: fullKey,
      label: formatLabel(key),
      value,
    }]

  })
}

export function getValueColor(value: unknown): string {

  if (typeof value !== 'string') {
    return 'text-slate-200'
  }

  const text = value.toLowerCase()

  if (/bearish|sell|negative|weak/.test(text)) {
    return 'text-red-400'
  }

  if (/bullish|buy|positive/.test(text)) {
    return 'text-emerald-400'
  }

  if (/neutral|hold|mixed/.test(text)) {
    return 'text-amber-400'
  }

  return 'text-slate-200'
}
