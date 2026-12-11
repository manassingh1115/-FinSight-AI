
import {
  Activity,
  LayoutDashboard,
  ChartCandlestick,
  BrainCircuit,
  TrendingUp,
  Wallet,
  ShieldCheck,
  FlaskConical,
  Bookmark,
  Settings,
  X,
} from 'lucide-react'

import { NavLink } from 'react-router-dom'

const navigation = [
  { name: 'Overview', path: '/', icon: LayoutDashboard },
  { name: 'Market Explorer', path: '/markets', icon: ChartCandlestick },
  { name: 'Technical Analysis', path: '/technical', icon: TrendingUp },
  { name: 'AI Predictions', path: '/predictions', icon: BrainCircuit },
  { name: 'Watchlist', path: '/watchlist', icon: Bookmark },
  { name: 'Portfolio', path: '/portfolio', icon: Wallet },
  { name: 'Risk Analytics', path: '/risk', icon: ShieldCheck },
  { name: 'Backtesting', path: '/backtesting', icon: FlaskConical },
  { name: 'Settings', path: '/settings', icon: Settings },
]

interface SidebarProps {
  onClose?: () => void
}

export default function Sidebar({ onClose }: SidebarProps) {
  return (
    <aside className="flex h-full w-64 flex-col border-r border-slate-800 bg-[#0c1320]">

      <div className="flex items-center gap-3 border-b border-slate-800 px-5 py-6">

        <div className="rounded-xl bg-blue-600 p-2.5">
          <Activity size={25} className="text-white" />
        </div>

        <div className="flex-1">
          <h1 className="text-xl font-bold">
            FinSight <span className="text-blue-400">AI</span>
          </h1>

          <p className="text-[10px] text-slate-500">
            FINANCIAL INTELLIGENCE
          </p>
        </div>

        {onClose && (
          <button onClick={onClose} aria-label="Close menu">
            <X size={20} />
          </button>
        )}

      </div>

      <div className="px-5 pb-3 pt-7 text-[10px] font-semibold tracking-widest text-slate-500">
        WORKSPACE
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3">

        {navigation.map((item) => {
          const Icon = item.icon

          return (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === '/'}
              onClick={onClose}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-4 py-3 text-sm transition ${
                  isActive
                    ? 'bg-blue-600/15 text-blue-400'
                    : 'text-slate-400 hover:bg-slate-800 hover:text-white'
                }`
              }
            >
              <Icon size={19} />
              {item.name}
            </NavLink>
          )
        })}

      </nav>

      <div className="border-t border-slate-800 p-5">

        <div className="rounded-xl border border-blue-500/20 bg-blue-500/5 p-4">

          <div className="mb-2 flex items-center gap-2 text-sm font-semibold text-blue-400">
            <BrainCircuit size={18} />
            AI Intelligence
          </div>

          <p className="text-xs leading-relaxed text-slate-400">
            Machine learning and explainable
            financial analytics.
          </p>

        </div>

        <p className="mt-4 text-center text-xs text-slate-600">
          FinSight AI v1.0
        </p>

      </div>

    </aside>
  )
}
