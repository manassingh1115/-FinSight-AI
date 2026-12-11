
import {
  Layers,
  PieChart,
  Activity,
  BarChart3
} from 'lucide-react'

import type {
  PortfolioAnalytics
} from '../api/portfolio'

import {
  formatPercent
} from '../utils/portfolio'


interface Props {
  analytics: PortfolioAnalytics
}


export default function PortfolioConcentration({
  analytics
}: Props) {

  const stocks = [...analytics.stock_allocation].sort(
    (a, b) =>
      b.allocation_percent - a.allocation_percent
  )

  const sectors = [...analytics.sector_allocation].sort(
    (a, b) =>
      b.allocation_percent - a.allocation_percent
  )

  if (stocks.length === 0) {

    return (

      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">

        <h2 className="text-lg font-semibold text-white">
          Portfolio Concentration
        </h2>

        <p className="mt-3 text-sm text-slate-400">
          No valued holdings available.
        </p>

      </section>
    )
  }

  const hhi = stocks.reduce(

    (total, stock) =>
      total + stock.allocation_percent ** 2,

    0
  )

  const effectiveStocks =
    hhi > 0 ? 10000 / hhi : 0

  const largestStock = stocks[0]

  const largestSector = sectors[0]

  const topThree = stocks.slice(0, 3).reduce(

    (total, stock) =>
      total + stock.allocation_percent,

    0
  )

  const concentration =
    hhi >= 2500
      ? 'High'
      : hhi >= 1500
        ? 'Moderate'
        : 'Low'

  const concentrationColor =
    concentration === 'High'
      ? 'text-red-400'
      : concentration === 'Moderate'
        ? 'text-amber-400'
        : 'text-emerald-400'

  const metrics = [
    {
      title: 'Largest Stock',
      value: formatPercent(
        largestStock.allocation_percent
      ),
      description: largestStock.symbol,
      icon: PieChart
    },
    {
      title: 'Largest Sector',
      value: formatPercent(
        largestSector?.allocation_percent
      ),
      description: largestSector?.sector ?? 'N/A',
      icon: Layers
    },
    {
      title: 'Top 3 Stock Weight',
      value: formatPercent(topThree),
      description: 'Combined allocation',
      icon: BarChart3
    },
    {
      title: 'Effective Stock Count',
      value: effectiveStocks.toFixed(2),
      description: `${stocks.length} distinct valued stocks`,
      icon: Activity
    }
  ]

  return (

    <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">

      <h2 className="text-lg font-semibold text-white">
        Portfolio Concentration
      </h2>

      <p className="mt-1 text-sm text-slate-400">
        Measure dependence on individual stocks and sectors
      </p>

      <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

        {metrics.map(metric => {

          const Icon = metric.icon

          return (

            <div
              key={metric.title}
              className="rounded-xl border border-slate-800 bg-slate-950 p-4"
            >

              <div className="flex items-center justify-between gap-2">

                <p className="text-xs text-slate-400">
                  {metric.title}
                </p>

                <Icon
                  size={18}
                  className="text-blue-400"
                />

              </div>

              <p className="mt-3 text-2xl font-bold text-white">
                {metric.value}
              </p>

              <p className="mt-1 text-xs text-slate-400">
                {metric.description}
              </p>

            </div>

          )
        })}

      </div>

      <div className="mt-5 rounded-xl bg-slate-950 p-5">

        <div className="flex flex-wrap items-center justify-between gap-3">

          <div>

            <p className="text-sm text-slate-400">
              Herfindahl–Hirschman Index
            </p>

            <p className="mt-2 text-2xl font-bold text-white">
              {hhi.toFixed(2)}
            </p>

          </div>

          <p className={`font-semibold ${concentrationColor}`}>
            {concentration} Concentration
          </p>

        </div>

        <div className="mt-5 h-3 overflow-hidden rounded-full bg-slate-800">

          <div
            className="h-full rounded-full bg-blue-500"
            style={{
              width: `${Math.min(hhi / 100, 100)}%`
            }}
          />

        </div>

        <div className="mt-2 flex justify-between text-xs text-slate-500">

          <span>0</span>
          <span>5,000</span>
          <span>10,000</span>

        </div>

        <p className="mt-4 text-xs leading-relaxed text-slate-400">

          HHI is calculated using squared stock allocation
          percentages. Higher values indicate greater
          concentration. Classification thresholds are
          illustrative and do not represent a validated
          investment risk rating.

        </p>

        {analytics.status === 'partial' && (

          <p className="mt-3 text-xs text-amber-400">

            Partial valuation: concentration is calculated
            using available holdings only.

          </p>

        )}

      </div>

    </section>
  )
}
