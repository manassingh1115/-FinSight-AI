
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ReferenceLine,
  Cell
} from 'recharts'

import type {
  PortfolioAnalytics
} from '../api/portfolio'

import {
  formatCurrency
} from '../utils/portfolio'


interface Props {
  analytics: PortfolioAnalytics
}

interface StockPerformance {
  symbol: string
  investment: number
  marketValue: number
  profitLoss: number
}


export default function PortfolioPerformance({
  analytics
}: Props) {

  const currency = analytics.summary.currency

  const grouped = new Map<string, StockPerformance>()

  for (const holding of analytics.holdings) {

    if (
      holding.status !== 'available' ||
      holding.current_value === null ||
      holding.profit_loss === null
    ) {
      continue
    }

    const existing = grouped.get(holding.symbol) ?? {
      symbol: holding.symbol,
      investment: 0,
      marketValue: 0,
      profitLoss: 0
    }

    existing.investment += holding.invested_amount

    existing.marketValue += holding.current_value

    existing.profitLoss += holding.profit_loss

    grouped.set(holding.symbol, existing)
  }

  const data = Array.from(grouped.values())

  const sortedProfit = [...data].sort(
    (a, b) => b.profitLoss - a.profitLoss
  )

  const tooltipStyle = {
    backgroundColor: '#0f172a',
    border: '1px solid #334155',
    borderRadius: 8,
    color: '#ffffff'
  }

  function compact(value: number) {

    return new Intl.NumberFormat(
      currency === 'INR' ? 'en-IN' : 'en-US',
      {
        notation: 'compact',
        maximumFractionDigits: 1
      }
    ).format(value)
  }

  if (data.length === 0) {

    return (

      <section className="rounded-xl border border-slate-800 bg-slate-900 p-8 text-center text-slate-400">

        No valued holdings available for performance analysis.

      </section>
    )
  }

  return (

    <div className="space-y-4">

      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">

        <h2 className="text-lg font-semibold text-white">
          Investment vs Market Value
        </h2>

        <p className="mt-1 text-sm text-slate-400">
          Compare purchase cost with current stock valuation
        </p>

        <div className="mt-5 h-80 overflow-x-auto">

          <div
            className="h-full"
            style={{
              minWidth: Math.max(320, data.length * 90)
            }}
          >

            <ResponsiveContainer width="100%" height="100%">

              <BarChart data={data}>

                <CartesianGrid
                  stroke="#334155"
                  strokeDasharray="3 3"
                  vertical={false}
                />

                <XAxis
                  dataKey="symbol"
                  tick={{
                    fill: '#94a3b8',
                    fontSize: 11
                  }}
                />

                <YAxis
                  tickFormatter={compact}
                  tick={{
                    fill: '#94a3b8',
                    fontSize: 11
                  }}
                />

                <Tooltip
                  contentStyle={tooltipStyle}
                  itemStyle={{ color: '#ffffff' }}
                  formatter={value =>
                    formatCurrency(Number(value), currency)
                  }
                />

                <Legend />

                <Bar
                  dataKey="investment"
                  name="Invested Amount"
                  fill="#64748b"
                  radius={[4, 4, 0, 0]}
                />

                <Bar
                  dataKey="marketValue"
                  name="Market Value"
                  fill="#3b82f6"
                  radius={[4, 4, 0, 0]}
                />

              </BarChart>

            </ResponsiveContainer>

          </div>

        </div>

      </section>


      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">

        <h2 className="text-lg font-semibold text-white">
          Unrealized Profit / Loss by Stock
        </h2>

        <p className="mt-1 text-sm text-slate-400">
          Combined performance of all valued purchase lots
        </p>

        <div
          className="mt-5"
          style={{
            height: Math.max(250, data.length * 55)
          }}
        >

          <ResponsiveContainer width="100%" height="100%">

            <BarChart
              data={sortedProfit}
              layout="vertical"
              margin={{
                top: 10,
                right: 20,
                bottom: 10,
                left: 20
              }}
            >

              <CartesianGrid
                stroke="#334155"
                strokeDasharray="3 3"
                horizontal={false}
              />

              <XAxis
                type="number"
                tickFormatter={compact}
                tick={{
                  fill: '#94a3b8',
                  fontSize: 11
                }}
              />

              <YAxis
                type="category"
                dataKey="symbol"
                width={100}
                tick={{
                  fill: '#94a3b8',
                  fontSize: 11
                }}
              />

              <ReferenceLine
                x={0}
                stroke="#94a3b8"
              />

              <Tooltip
                contentStyle={tooltipStyle}
                itemStyle={{ color: '#ffffff' }}
                formatter={value =>
                  formatCurrency(Number(value), currency)
                }
              />

              <Bar
                dataKey="profitLoss"
                name="Unrealized P&L"
                barSize={24}
              >

                {sortedProfit.map(item => (

                  <Cell
                    key={item.symbol}
                    fill={
                      item.profitLoss >= 0
                        ? '#22c55e'
                        : '#ef4444'
                    }
                  />

                ))}

              </Bar>

            </BarChart>

          </ResponsiveContainer>

        </div>

      </section>

      {analytics.status === 'partial' && (

        <p className="text-xs text-amber-400">
          Charts exclude holdings with unavailable market prices.
        </p>

      )}

    </div>
  )
}
