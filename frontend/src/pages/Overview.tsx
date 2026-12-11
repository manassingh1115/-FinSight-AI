
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'

import {
  Activity,
  ChartCandlestick,
  TrendingUp,
  BrainCircuit,
  ScanSearch,
  Bookmark,
  Wallet,
  ShieldAlert,
  ArrowUpRight,
  Database,
  Layers,
  Server,
  RefreshCw
} from 'lucide-react'

import api from '../api/client'
import { backtestingApi } from '../api/backtesting'

const modules = [

  {
    title: 'Market Explorer',
    description:
      'Explore stocks, company information, historical prices and market data.',
    path: '/markets',
    icon: ChartCandlestick,
    color: 'text-blue-400',
    background: 'bg-blue-500/10',
    category: 'MARKET DATA'
  },

  {
    title: 'Technical Analysis',
    description:
      'Analyze momentum, trends, volatility, volume and technical indicators.',
    path: '/technical',
    icon: TrendingUp,
    color: 'text-emerald-400',
    background: 'bg-emerald-500/10',
    category: 'ANALYTICS'
  },

  {
    title: 'AI Predictions',
    description:
      'Explore machine learning forecasts, model evaluations and validation results.',
    path: '/predictions',
    icon: BrainCircuit,
    color: 'text-violet-400',
    background: 'bg-violet-500/10',
    category: 'MACHINE LEARNING'
  },

  {
    title: 'SHAP Explainability',
    description:
      'Understand model predictions through feature importance and SHAP contributions.',
    path: '/explainability',
    icon: ScanSearch,
    color: 'text-purple-400',
    background: 'bg-purple-500/10',
    category: 'EXPLAINABLE AI'
  },

  {
    title: 'Watchlists',
    description:
      'Create personalized stock watchlists and monitor market performance.',
    path: '/watchlist',
    icon: Bookmark,
    color: 'text-amber-400',
    background: 'bg-amber-500/10',
    category: 'WORKSPACE'
  },

  {
    title: 'Portfolio Analytics',
    description:
      'Track holdings, valuations, allocation, concentration and historical performance.',
    path: '/portfolio',
    icon: Wallet,
    color: 'text-cyan-400',
    background: 'bg-cyan-500/10',
    category: 'PORTFOLIO'
  },

  {
    title: 'Risk Analytics',
    description:
      'Evaluate drawdown, volatility, Sharpe ratio and benchmark-relative performance.',
    path: '/risk',
    icon: ShieldAlert,
    color: 'text-red-400',
    background: 'bg-red-500/10',
    category: 'RISK MANAGEMENT'
  },

  {
    title: 'Strategy Backtesting',
    description:
      'Inspect historical simulations, trade ledgers, execution costs and equity curves.',
    path: '/backtesting',
    icon: Activity,
    color: 'text-teal-400',
    background: 'bg-teal-500/10',
    category: 'STRATEGY RESEARCH'
  }

]

const technologies = [
  'React',
  'TypeScript',
  'FastAPI',
  'PostgreSQL',
  'Python',
  'Scikit-learn',
  'XGBoost',
  'TensorFlow',
  'SHAP',
  'Recharts'
]

export default function Overview() {

  const healthQuery = useQuery({

    queryKey: ['backend-health'],

    queryFn: async () => {
      const response = await api.get('/analysis/health')
      return response.data
    },

    retry: false,

    staleTime: 15000,

    refetchInterval: 30000

  })

  const backtestQuery = useQuery({

    queryKey: ['backtest-status'],

    queryFn: backtestingApi.getStatus,

    retry: false,

    staleTime: 60000

  })

  const availableHorizons =
    backtestQuery.data?.horizons.filter(
      item => item.available
    ).length

  const stats = [

    {
      title: 'Analytics Modules',
      value: String(modules.length),
      icon: Layers,
      color: 'text-blue-400'
    },

    {
      title: 'Prediction Horizons',
      value: '1 / 5 / 10 Days',
      icon: BrainCircuit,
      color: 'text-violet-400'
    },

    {
      title: 'Backtest Reports Ready',
      value: availableHorizons === undefined
        ? 'N/A'
        : `${availableHorizons} / 3`,
      icon: Database,
      color: 'text-cyan-400'
    },

    {
      title: 'Backend Connection',
      value: healthQuery.isPending
        ? 'Checking'
        : healthQuery.isSuccess && !healthQuery.isError
          ? 'Online'
          : 'Offline',
      icon: Server,
      color: healthQuery.isPending
        ? 'text-slate-400'
        : healthQuery.isSuccess && !healthQuery.isError
          ? 'text-emerald-400'
          : 'text-red-400'
    }

  ]

  return (

    <div className="space-y-7">

      <section className="relative overflow-hidden rounded-2xl border border-blue-500/20 bg-gradient-to-br from-blue-950 via-slate-900 to-slate-950 p-6 sm:p-9">

        <div className="relative z-10">

          <p className="text-xs font-semibold tracking-widest text-blue-400">

            AI-POWERED FINANCIAL INTELLIGENCE

          </p>

          <h1 className="mt-4 text-3xl font-bold text-white sm:text-4xl">

            Welcome to FinSight AI

          </h1>

          <p className="mt-4 max-w-2xl text-sm leading-relaxed text-slate-400 sm:text-base">

            An integrated platform for market research,
            machine learning predictions, portfolio analytics,
            explainable AI and historical strategy evaluation.

          </p>

          <div className="mt-6 flex flex-wrap gap-3">

            <Link
              to="/markets"
              className="flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-3 text-sm font-medium text-white hover:bg-blue-500"
            >

              Explore Markets

              <ArrowUpRight size={17} />

            </Link>

            <Link
              to="/predictions"
              className="rounded-lg border border-slate-700 bg-slate-900 px-5 py-3 text-sm text-white hover:bg-slate-800"
            >

              AI Predictions

            </Link>

          </div>

        </div>

        <Activity
          size={230}
          className="absolute -bottom-12 -right-8 text-blue-500/10"
        />

      </section>


      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

        {stats.map(item => {

          const Icon = item.icon

          return (

            <div
              key={item.title}
              className="rounded-xl border border-slate-800 bg-slate-900 p-5"
            >

              <div className="flex items-center justify-between gap-2">

                <p className="text-sm text-slate-400">

                  {item.title}

                </p>

                <Icon
                  size={21}
                  className={item.color}
                />

              </div>

              <p className={`mt-4 text-2xl font-bold ${item.color}`}>

                {item.value}

              </p>

            </div>

          )

        })}

      </div>


      <section>

        <div className="mb-5">

          <h2 className="text-xl font-semibold text-white">

            Intelligence Workspace

          </h2>

          <p className="mt-1 text-sm text-slate-400">

            Access the financial research and analytics modules.

          </p>

        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 2xl:grid-cols-4">

          {modules.map(module => {

            const Icon = module.icon

            return (

              <Link
                key={module.path}
                to={module.path}
                className="group rounded-xl border border-slate-800 bg-slate-900 p-5 transition-all hover:border-blue-500/40 hover:bg-slate-800/60"
              >

                <div className="flex items-start justify-between">

                  <div className={`rounded-xl p-3 ${module.background}`}>

                    <Icon
                      size={25}
                      className={module.color}
                    />

                  </div>

                  <ArrowUpRight
                    size={19}
                    className="text-slate-500 transition-colors group-hover:text-blue-400"
                  />

                </div>

                <p className="mt-5 text-[10px] font-semibold tracking-widest text-slate-500">

                  {module.category}

                </p>

                <h3 className="mt-2 text-lg font-semibold text-white">

                  {module.title}

                </h3>

                <p className="mt-2 text-sm leading-relaxed text-slate-400">

                  {module.description}

                </p>

                <p className="mt-5 text-sm font-medium text-blue-400">

                  Open Module

                </p>

              </Link>

            )

          })}

        </div>

      </section>


      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">

        <div className="flex items-center justify-between gap-3">

          <div>

            <h2 className="text-xl font-semibold text-white">

              Backtesting Report Availability

            </h2>

            <p className="mt-1 text-sm text-slate-400">

              Generated historical simulation artifacts

            </p>

          </div>

          <button
            aria-label="Refresh report availability"
            onClick={() => backtestQuery.refetch()}
            disabled={backtestQuery.isFetching}
            className="rounded-lg bg-slate-800 p-3 text-slate-300 disabled:opacity-50"
          >

            <RefreshCw
              size={18}
              className={
                backtestQuery.isFetching
                  ? 'animate-spin'
                  : ''
              }
            />

          </button>

        </div>

        {backtestQuery.isPending && (

          <p className="mt-5 text-sm text-slate-400">

            Checking report availability...

          </p>

        )}

        {backtestQuery.isError && (

          <p className="mt-5 text-sm text-red-400">

            Unable to retrieve report availability.

          </p>

        )}

        <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-3">

          {backtestQuery.data?.horizons.map(item => (

            <div
              key={item.horizon}
              className="rounded-lg border border-slate-800 bg-slate-950 p-4"
            >

              <div className="flex items-center justify-between">

                <p className="font-medium text-white">

                  {item.horizon}-Day Horizon

                </p>

                <span className={`h-2.5 w-2.5 rounded-full ${
                  item.available
                    ? 'bg-emerald-400'
                    : 'bg-amber-400'
                }`} />

              </div>

              <p className={`mt-3 text-sm ${
                item.available
                  ? 'text-emerald-400'
                  : 'text-amber-400'
              }`}>

                {item.available
                  ? 'Artifacts Available'
                  : 'Artifacts Incomplete'}

              </p>

              <div className="mt-3 space-y-1 text-xs text-slate-400">

                {Object.entries(item.artifacts).map(
                  ([name, available]) => (

                    <p key={name}>

                      {name}: {available ? 'Available' : 'Missing'}

                    </p>

                  )
                )}

              </div>

            </div>

          ))}

        </div>

      </section>


      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">

        <h2 className="text-lg font-semibold text-white">

          Technology Stack

        </h2>

        <div className="mt-4 flex flex-wrap gap-2">

          {technologies.map(technology => (

            <span
              key={technology}
              className="rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs text-slate-300"
            >

              {technology}

            </span>

          ))}

        </div>

      </section>


      <footer className="rounded-xl border border-slate-800 bg-slate-900 p-5 text-xs leading-relaxed text-slate-400">

        FinSight AI is a financial research and educational
        analytics platform. Market data may be delayed.
        Machine learning predictions and historical simulations
        do not guarantee future investment performance.

      </footer>

    </div>

  )
}
