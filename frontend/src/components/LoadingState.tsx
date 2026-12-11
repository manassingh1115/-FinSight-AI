
import { LoaderCircle } from 'lucide-react'

interface LoadingStateProps {
  message?: string
}

export default function LoadingState({
  message = 'Loading financial data...',
}: LoadingStateProps) {
  return (
    <div className="flex min-h-64 flex-col items-center justify-center rounded-xl border border-slate-800 bg-[#101827] p-8">

      <LoaderCircle
        size={36}
        className="mb-4 animate-spin text-blue-400"
      />

      <p className="text-sm text-slate-400">
        {message}
      </p>

    </div>
  )
}
