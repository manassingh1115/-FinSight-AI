
import { Construction } from 'lucide-react'
import { useSearchParams } from 'react-router-dom'

interface ModulePageProps {
  title: string
  description: string
}

export default function ModulePage({
  title,
  description,
}: ModulePageProps) {

  const [params] = useSearchParams()
  const symbol = params.get('symbol')

  return (
    <div className="space-y-6">

      <div>
        <h1 className="text-3xl font-bold">
          {title}
        </h1>

        <p className="mt-2 text-sm text-slate-400">
          {description}
        </p>
      </div>

      {symbol && (
        <div className="rounded-xl border border-blue-500/30 bg-blue-500/10 p-4 text-blue-400">
          Selected stock: {symbol}
        </div>
      )}

      <div className="flex min-h-80 flex-col items-center justify-center rounded-2xl border border-slate-800 bg-[#101827] p-8 text-center">

        <div className="mb-5 rounded-2xl bg-blue-500/10 p-5 text-blue-400">
          <Construction size={40} />
        </div>

        <h2 className="mb-3 text-xl font-semibold">
          Module Under Development
        </h2>

        <p className="max-w-md text-sm text-slate-400">
          This module will be connected to the
          FinSight AI backend in the upcoming
          development steps.
        </p>

      </div>

    </div>
  )
}
