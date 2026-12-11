
import { useState } from 'react'

import { useQuery } from '@tanstack/react-query'

import {
  AreaChart,
  Area,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ReferenceLine
} from 'recharts'

import {
  RefreshCw,
  AlertTriangle
} from 'lucide-react'

import {
  portfolioHistoryApi
} from '../api/portfolioHistory'

import type {
  HistoryPeriod
} from '../api/portfolioHistory'

import {
  formatCurrency,
  formatPercent,
  formatDate,
  getProfitColor
} from '../utils/portfolio'


interface Props {
  portfolioId: number
}

type ChartMode =
  | 'value'
  | 'profit'
  | 'return'


const PERIODS: {
  label: string
  value: HistoryPeriod
}[] = [
  { label: '1M', value: '1mo' },
  { label: '3M', value: '3mo' },
  { label: '6M', value: '6mo' },
  { label: '1Y', value: '1y' },
  { label: '2Y', value: '2y' }
]


export default function PortfolioHistory({
  portfolioId
}: Props) {

  const [period, setPeriod] =
    useState<HistoryPeriod>('1y')

  const [mode, setMode] =
    useState<ChartMode>('value')

  const query = useQuery({

    queryKey: [
      'portfolio-history',
      portfolioId,
      period
    ],

    queryFn: () =>
      portfolioHistoryApi.getHistory(
        portfolioId,
        period
      ),

    enabled: portfolioId > 0,

    staleTime: 60000

  })

  const history = query.data

  const currency = history?.currency ?? 'INR'

  const summary = history?.summary

  const data = history?.data ?? []

  const tooltipStyle = {
    backgroundColor: '#0f172a',
    border: '1px solid #334155',
    borderRadius: 8,
    color: '#ffffff'
  }


  function compact(value: number) {

    if (mode === 'return') {
      return `${value.toFixed(1)}%`
    }

    return new Intl.NumberFormat(
      currency === 'INR' ? 'en-IN' : 'en-US',
      {
        notation: 'compact',
        maximumFractionDigits: 1
      }
    ).format(value)
  }


  function tooltipValue(value: unknown) {

    if (value === null || value === undefined) {
      return 'N/A'
    }

    return mode === 'return'
      ? formatPercent(Number(value), true)
      : formatCurrency(Number(value), currency)
  }


  return (

    <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">

      <div className="flex flex-wrap items-center justify-between gap-4">

        <div>

          <h2 className="text-xl font-bold text-white">
            Historical Portfolio Performance
          </h2>

          <p className="mt-1 text-sm text-slate-400">
            Reconstructed valuation of recorded holdings
          </p>

        </div>

        <button
          onClick={() => query.refetch()}
          disabled={query.isFetching}
          className="flex items-center gap-2 rounded-lg bg-slate-800 px-3 py-2 text-sm text-white disabled:opacity-50"
        >

          <RefreshCw
            size={16}
            className={
              query.isFetching
                ? 'animate-spin'
                : ''
            }
          />

          Refresh

        </button>

      </div>


      <div className="mt-5 flex flex-wrap items-center justify-between gap-3">

        <div className="flex flex-wrap gap-2">

          {PERIODS.map(item => (

            <button
              key={item.value}
              onClick={() => setPeriod(item.value)}
              className={`rounded-lg px-3 py-2 text-sm ${
                period === item.value
                  ? 'bg-blue-600 text-white'
                  : 'bg-slate-800 text-slate-400'
              }`}
            >
              {item.label}
            </button>

          ))}

        </div>

        <div className="flex flex-wrap gap-2">

          {([
            ['value', 'Portfolio Value'],
            ['profit', 'Profit / Loss'],
            ['return', 'Return %']
          ] as const).map(([value, label]) => (

            <button
              key={value}
              onClick={() => setMode(value)}
              className={`rounded-lg px-3 py-2 text-sm ${
                mode === value
                  ? 'bg-blue-600 text-white'
                  : 'bg-slate-800 text-slate-400'
              }`}
            >
              {label}
            </button>

          ))}

        </div>

      </div>


      {query.isPending && (

        <div className="flex h-64 items-center justify-center text-slate-400">
          Calculating historical portfolio performance...
        </div>

      )}


      {query.isError && (

        <div className="mt-5 rounded-lg bg-red-500/10 p-4 text-red-400">

          Unable to retrieve portfolio history.

          <button
            onClick={() => query.refetch()}
            className="ml-3 underline"
          >
            Retry
          </button>

        </div>

      )}


      {history?.status === 'partial' && (

        <div className="mt-5 flex gap-3 rounded-lg border border-amber-500/30 bg-amber-500/10 p-4">

          <AlertTriangle
            size={20}
            className="shrink-0 text-amber-400"
          />

          <p className="text-sm text-amber-400">

            Some historical prices are unavailable.
            Incomplete valuations appear as gaps in the chart.

          </p>

        </div>

      )}


      {history && data.length === 0 && (

        <div className="flex h-64 items-center justify-center text-slate-400">

          {history.status === 'unavailable'
            ? 'Historical market data is unavailable.'
            : 'No historical holdings in this period.'}

        </div>

      )}


      {summary && (

        <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">

          {[
            {
              label: 'Invested Capital',
              value: formatCurrency(
                summary.latest_investment,
                currency
              ),
              color: 'text-white'
            },
            {
              label: 'Latest Historical Value',
              value: formatCurrency(
                summary.latest_portfolio_value,
                currency
              ),
              color: 'text-white'
            },
            {
              label: 'Unrealized P&L',
              value: formatCurrency(
                summary.latest_profit_loss,
                currency
              ),
              color: getProfitColor(
                summary.latest_profit_loss
              )
            },
            {
              label: 'Cost-Basis Return',
              value: formatPercent(
                summary.latest_return_percent,
                true
              ),
              color: getProfitColor(
                summary.latest_return_percent
              )
            }
          ].map(item => (

            <div
              key={item.label}
              className="rounded-lg border border-slate-800 bg-slate-950 p-4"
            >

              <p className="text-xs text-slate-400">
                {item.label}
              </p>

              <p className={`mt-2 text-xl font-bold ${item.color}`}>
                {item.value}
              </p>

            </div>

          ))}

        </div>

      )}


      {data.length > 0 && (

        <div className="mt-6 h-96">

          <ResponsiveContainer
            width="100%"
            height="100%"
          >

            {mode === 'value' ? (

              <AreaChart data={data}>

                <defs>

                  <linearGradient
                    id={`history-gradient-${portfolioId}`}
                    x1="0"
                    y1="0"
                    x2="0"
                    y2="1"
                  >

                    <stop
                      offset="0%"
                      stopColor="#3b82f6"
                      stopOpacity={0.4}
                    />

                    <stop
                      offset="100%"
                      stopColor="#3b82f6"
                      stopOpacity={0}
                    />

                  </linearGradient>

                </defs>

                <CartesianGrid
                  stroke="#334155"
                  strokeDasharray="3 3"
                  vertical={false}
                />

                <XAxis
                  dataKey="date"
                  tickFormatter={formatDate}
                  minTickGap={40}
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
                  labelFormatter={value =>
                    formatDate(String(value))
                  }
                  formatter={tooltipValue}
                />

                <Legend />

                <Area
                  type="linear"
                  dataKey="portfolio_value"
                  name="Portfolio Value"
                  stroke="#60a5fa"
                  strokeWidth={2}
                  fill={`url(#history-gradient-${portfolioId})`}
                  connectNulls={false}
                  isAnimationActive={false}
                />

                <Area
                  type="stepAfter"
                  dataKey="invested_amount"
                  name="Invested Capital"
                  stroke="#94a3b8"
                  strokeDasharray="5 5"
                  fill="none"
                  isAnimationActive={false}
                />

              </AreaChart>

            ) : (

              <LineChart data={data}>

                <CartesianGrid
                  stroke="#334155"
                  strokeDasharray="3 3"
                  vertical={false}
                />

                <XAxis
                  dataKey="date"
                  tickFormatter={formatDate}
                  minTickGap={40}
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
                  labelFormatter={value =>
                    formatDate(String(value))
                  }
                  formatter={tooltipValue}
                />

                <Legend />

                <ReferenceLine
                  y={0}
                  stroke="#94a3b8"
                  strokeDasharray="5 5"
                />

                <Line
                  type="linear"
                  dataKey={
                    mode === 'profit'
                      ? 'profit_loss'
                      : 'return_percent'
                  }
                  name={
                    mode === 'profit'
                      ? 'Unrealized P&L'
                      : 'Cost-Basis Return'
                  }
                  stroke="#14b8a6"
                  strokeWidth={2}
                  dot={false}
                  connectNulls={false}
                  isAnimationActive={false}
                />

              </LineChart>

            )}

          </ResponsiveContainer>

        </div>

      )}


      {summary && (

        <div className="mt-4 grid grid-cols-2 gap-3 text-sm lg:grid-cols-4">

          <div>

            <p className="text-slate-400">
              Start Date
            </p>

            <p className="mt-1 text-white">
              {formatDate(summary.start_date)}
            </p>

          </div>

          <div>

            <p className="text-slate-400">
              End Date
            </p>

            <p className="mt-1 text-white">
              {formatDate(summary.end_date)}
            </p>

          </div>

          <div>

            <p className="text-slate-400">
              Highest Value
            </p>

            <p className="mt-1 text-white">
              {formatCurrency(
                summary.highest_portfolio_value,
                currency
              )}
            </p>

          </div>

          <div>

            <p className="text-slate-400">
              Complete Valuations
            </p>

            <p className="mt-1 text-white">
              {summary.complete_records}
              {' / '}
              {summary.total_records}
            </p>

          </div>

        </div>

      )}


      {(history?.unavailable.length ?? 0) > 0 && (

        <div className="mt-5 text-sm text-amber-400">

          {history?.unavailable.map(item => (

            <p key={item.symbol}>
              {item.symbol}: {item.error}
            </p>

          ))}

        </div>

      )}


      {history?.limitations && (

        <details className="mt-5 rounded-lg bg-slate-950 p-4 text-xs text-slate-400">

          <summary className="cursor-pointer font-medium text-slate-300">
            Methodology and Limitations
          </summary>

          <p className="mt-3">
            {history.methodology}
          </p>

          <ul className="mt-3 list-disc space-y-1 pl-4">

            {history.limitations.map(item => (

              <li key={item}>
                {item}
              </li>

            ))}

          </ul>

          <p className="mt-3">
            Source: {history.source}
          </p>

        </details>

      )}

    </section>
  )
}
