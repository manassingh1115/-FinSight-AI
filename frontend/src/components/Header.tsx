
import { useQuery } from '@tanstack/react-query'
import { useLocation } from 'react-router-dom'

import {
  Menu,
  Wifi,
  WifiOff,
  Clock,
  UserCircle
} from 'lucide-react'

import api from '../api/client'

interface HeaderProps {
  onMenuClick?: () => void
}

const pageNames: Record<string, string> = {
  '/': 'Dashboard Overview',
  '/markets': 'Market Explorer',
  '/technical': 'Technical Analysis',
  '/predictions': 'AI Predictions',
  '/explainability': 'SHAP Explainability',
  '/watchlist': 'Watchlists',
  '/portfolio': 'Portfolio Analytics',
  '/risk': 'Risk Analytics',
  '/backtesting': 'Strategy Backtesting',
  '/settings': 'Settings'
}

export default function Header({
  onMenuClick
}: HeaderProps) {

  const location = useLocation()

  const health = useQuery({

    queryKey: ['backend-health'],

    queryFn: async () => {
      const response = await api.get('/analysis/health')
      return response.data
    },

    retry: false,

    refetchInterval: 30000,

    staleTime: 15000

  })

  const connected = health.isSuccess && !health.isError

  const today = new Date().toLocaleDateString(
    'en-IN',
    {
      day: 'numeric',
      month: 'short',
      year: 'numeric'
    }
  )

  return (

    <header className="sticky top-0 z-30 flex min-h-20 items-center justify-between gap-3 border-b border-slate-800 bg-slate-950/95 px-4 backdrop-blur lg:px-6">

      <div className="flex min-w-0 items-center gap-3">

        <button
          aria-label="Open navigation"
          onClick={onMenuClick}
          className="rounded-lg p-2 text-slate-300 hover:bg-slate-800 lg:hidden"
        >

          <Menu size={24} />

        </button>

        <div className="min-w-0">

          <p className="truncate text-sm font-semibold text-white sm:text-lg">

            {pageNames[location.pathname] ?? 'FinSight AI'}

          </p>

          <p className="hidden text-xs text-slate-500 sm:block">
            Financial Intelligence Platform
          </p>

        </div>

      </div>

      <div className="flex shrink-0 items-center gap-3">

        <div className="hidden items-center gap-2 text-sm text-slate-400 xl:flex">

          <Clock size={16} />

          {today}

        </div>

        <div
          role="status"
          className={`flex items-center gap-2 rounded-full
          px-3 py-2 text-xs ${
            health.isPending
              ? 'bg-slate-800 text-slate-400'
              : connected
                ? 'bg-emerald-500/10 text-emerald-400'
                : 'bg-red-500/10 text-red-400'
          }`}
        >

          {connected
            ? <Wifi size={15} />
            : <WifiOff size={15} />}

          {health.isPending
            ? 'Connecting'
            : connected
              ? 'API Online'
              : 'API Offline'}

        </div>

        <UserCircle
          size={32}
          className="hidden text-slate-400 sm:block"
          aria-label="Local workspace"
        />

      </div>

    </header>

  )
}
