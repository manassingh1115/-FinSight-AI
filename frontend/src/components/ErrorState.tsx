
import {
  AlertCircle,
  RefreshCw,
} from 'lucide-react'

interface ErrorStateProps {
  message: string
  onRetry?: () => void
}

export default function ErrorState({
  message,
  onRetry,
}: ErrorStateProps) {
  return (
    <div className="flex min-h-64 flex-col items-center justify-center rounded-xl border border-red-500/20 bg-[#101827] p-8 text-center">

      <div className="mb-4 rounded-full bg-red-500/10 p-4">
        <AlertCircle
          size={30}
          className="text-red-400"
        />
      </div>

      <h2 className="mb-2 text-lg font-semibold">
        Unable to load data
      </h2>

      <p className="max-w-md text-sm text-slate-400">
        {message}
      </p>

      {onRetry && (
        <button
          onClick={onRetry}
          className="mt-5 flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-500"
        >
          <RefreshCw size={16} />
          Try Again
        </button>
      )}

    </div>
  )
}
