
import { NavLink } from 'react-router-dom'

import {
  LayoutDashboard,
  ChartCandlestick,
  TrendingUp,
  BrainCircuit,
  ScanSearch,
  Bookmark,
  Wallet,
  ShieldAlert,
  Activity,
  Settings,
  X
} from 'lucide-react'

interface SidebarProps {
  isOpen?: boolean
  onClose?: () => void
}

const groups = [
  {
    title: 'WORKSPACE',
    items: [
      {
        name: 'Overview',
        path: '/',
        icon: LayoutDashboard
      },
      {
        name: 'Market Explorer',
        path: '/markets',
        icon: ChartCandlestick
      },
      {
        name: 'Technical Analysis',
        path: '/technical',
        icon: TrendingUp
      }
    ]
  },
  {
    title: 'AI INTELLIGENCE',
    items: [
      {
        name: 'AI Predictions',
        path: '/predictions',
        icon: BrainCircuit
      },
      {
        name: 'SHAP Explainability',
        path: '/explainability',
        icon: ScanSearch
      }
    ]
  },
  {
    title: 'INVESTMENT ANALYTICS',
    items: [
      {
        name: 'Watchlists',
        path: '/watchlist',
        icon: Bookmark
      },
      {
        name: 'Portfolio Analytics',
        path: '/portfolio',
        icon: Wallet
      },
      {
        name: 'Risk Analytics',
        path: '/risk',
        icon: ShieldAlert
      },
      {
        name: 'Strategy Backtesting',
        path: '/backtesting',
        icon: Activity
      }
    ]
  },
  {
    title: 'SYSTEM',
    items: [
      {
        name: 'Settings',
        path: '/settings',
        icon: Settings
      }
    ]
  }
]

export default function Sidebar({
  isOpen = false,
  onClose
}: SidebarProps) {

  return (
    <aside
      className={`fixed inset-y-0 left-0 z-50 flex w-64
      flex-col border-r border-slate-800 bg-slate-950
      transition-transform duration-200
      ${isOpen ? 'translate-x-0' : '-translate-x-full'}
      lg:translate-x-0`}
    >

      <div className="flex h-20 shrink-0 items-center justify-between border-b border-slate-800 px-5">

        <div className="flex items-center gap-3">

          <div className="rounded-xl bg-blue-600 p-2.5">

            <Activity
              size={25}
              className="text-white"
            />

          </div>

          <div>

            <h1 className="text-xl font-bold text-white">
              FinSight AI
            </h1>

            <p className="text-xs text-slate-400">
              Financial Intelligence
            </p>

          </div>

        </div>

        <button
          aria-label="Close navigation"
          onClick={onClose}
          className="text-slate-400 lg:hidden"
        >
          <X size={20} />
        </button>

      </div>

      <nav className="flex-1 space-y-6 overflow-y-auto px-3 py-6">

        {groups.map(group => (

          <section key={group.title}>

            <p className="mb-3 px-3 text-[10px] font-semibold tracking-widest text-slate-500">

              {group.title}

            </p>

            <div className="space-y-1">

              {group.items.map(item => {

                const Icon = item.icon

                return (

                  <NavLink
                    key={item.path}
                    to={item.path}
                    end={item.path === '/'}
                    onClick={onClose}
                    className={({ isActive }) =>
                      `flex items-center gap-3 rounded-lg
                      px-3 py-3 text-sm font-medium
                      transition-colors ${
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

            </div>

          </section>

        ))}

      </nav>

      <div className="border-t border-slate-800 p-4">

        <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">

          <p className="text-sm font-semibold text-white">
            FinSight AI
          </p>

          <p className="mt-1 text-xs text-slate-400">
            Version 1.0.0
          </p>

          <p className="mt-3 text-xs text-slate-500">
            Research and financial analytics platform
          </p>

        </div>

      </div>

    </aside>
  )
}
