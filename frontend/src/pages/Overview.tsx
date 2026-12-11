
import {
  Activity,
  BrainCircuit,
  ChartCandlestick,
  ShieldCheck,
  TrendingUp,
  ArrowUpRight,
  FlaskConical,
  Wallet,
} from 'lucide-react'

import { Link } from 'react-router-dom'

const metrics = [
  {
    name: 'Prediction Horizons',
    value: '3',
    description: '1, 5 and 10 trading days',
    icon: BrainCircuit,
  },
  {
    name: 'Market Coverage',
    value: 'Global',
    description: 'Indian and international symbols',
    icon: ChartCandlestick,
  },
  {
    name: 'Risk Intelligence',
    value: 'Analytics',
    description: 'Volatility and drawdown metrics',
    icon: ShieldCheck,
  },
  {
    name: 'Model Explainability',
    value: 'SHAP',
    description: 'Feature attribution analysis',
    icon: Activity,
  },
]

const modules = [
  {
    title: 'Market Explorer',
    description: 'Explore stocks and historical market data.',
    icon: ChartCandlestick,
    path: '/markets',
  },
  {
    title: 'Technical Analysis',
    description: 'Analyze momentum, trends and indicators.',
    icon: TrendingUp,
    path: '/technical',
  },
  {
    title: 'AI Predictions',
    description: 'Explore trained model reports and explanations.',
    icon: BrainCircuit,
    path: '/predictions',
  },
  {
    title: 'Portfolio Analytics',
    description: 'Monitor portfolio allocation and performance.',
    icon: Wallet,
    path: '/portfolio',
  },
  {
    title: 'Risk Analytics',
    description: 'Explore risk-adjusted performance metrics.',
    icon: ShieldCheck,
    path: '/risk',
  },
  {
    title: 'Strategy Backtesting',
    description: 'Evaluate historical trading strategies.',
    icon: FlaskConical,
    path: '/backtesting',
  },
]

export default function Overview() {

  return (
    <div className="space-y-8">

      <section>

        <p className="mb-2 text-xs font-semibold tracking-widest text-blue-400">
          FINANCIAL INTELLIGENCE PLATFORM
        </p>

        <h1 className="text-3xl font-bold text-white">
          Market Overview
        </h1>

        <p className="mt-2 text-sm text-slate-400">
          Your centralized workspace for financial
          analysis and AI-powered insights.
        </p>

      </section>

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">

        {metrics.map((metric) => {
          const Icon = metric.icon

          return (
            <div
              key={metric.name}
              className="rounded-xl border border-slate-800 bg-[#101827] p-5"
            >

              <div className="mb-5 flex items-center justify-between">

                <span className="text-sm text-slate-400">
                  {metric.name}
                </span>

                <Icon
                  size={20}
                  className="text-blue-400"
                />

              </div>

              <h2 className="text-2xl font-bold text-white">
                {metric.value}
              </h2>

              <p className="mt-2 text-xs text-slate-500">
                {metric.description}
              </p>

            </div>
          )
        })}

      </section>

      <section className="rounded-2xl border border-blue-500/20 bg-linear-to-r from-[#101f38] to-[#101827] p-7">

        <div className="mb-4 flex items-center gap-3 text-blue-400">
          <BrainCircuit size={28} />
          <span className="text-sm font-semibold">
            FINSIGHT AI ENGINE
          </span>
        </div>

        <h2 className="mb-3 text-2xl font-bold">
          Intelligent Financial Analytics
        </h2>

        <p className="max-w-2xl text-sm leading-relaxed text-slate-400">
          Explore machine learning model evaluations,
          technical indicators, portfolio backtesting
          and explainable AI within one platform.
        </p>

        <Link
          to="/predictions"
          className="mt-6 inline-flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-3 text-sm font-medium text-white hover:bg-blue-500"
        >
          Explore AI Intelligence
          <ArrowUpRight size={17} />
        </Link>

      </section>

      <section>

        <h2 className="mb-5 text-xl font-semibold">
          Analytics Workspace
        </h2>

        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">

          {modules.map((module) => {

            const Icon = module.icon

            return (
              <Link
                key={module.path}
                to={module.path}
                className="rounded-xl border border-slate-800 bg-[#101827] p-6 transition hover:border-blue-500/50"
              >

                <div className="mb-5 flex items-center justify-between">

                  <div className="rounded-xl bg-blue-500/10 p-3 text-blue-400">
                    <Icon size={24} />
                  </div>

                  <ArrowUpRight
                    size={18}
                    className="text-slate-500"
                  />

                </div>

                <h3 className="mb-2 font-semibold">
                  {module.title}
                </h3>

                <p className="text-sm leading-relaxed text-slate-400">
                  {module.description}
                </p>

              </Link>
            )
          })}

        </div>

      </section>

      <footer className="border-t border-slate-800 pt-5 text-xs text-slate-500">
        FinSight AI — Financial research and educational
        analytics. Model outputs are not guaranteed forecasts.
      </footer>

    </div>
  )
}
