
import {
  formatValue,
  getValueColor,
} from '../utils/analysis'

interface IndicatorCardProps {
  label: string
  value: unknown
  description?: string
}

export default function IndicatorCard({
  label,
  value,
  description,
}: IndicatorCardProps) {

  return (
    <div className="min-w-0 rounded-xl border border-slate-800 bg-[#101827] p-4">

      <p className="text-xs text-slate-400">
        {label}
      </p>

      <p className={`mt-3 break-words text-lg font-semibold ${getValueColor(value)}`}>
        {formatValue(value)}
      </p>

      {description && (
        <p className="mt-2 break-words text-xs text-slate-500">
          {description}
        </p>
      )}

    </div>
  )
}
