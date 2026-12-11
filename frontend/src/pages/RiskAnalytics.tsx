
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'

import {
  ShieldAlert,
  Activity,
  TrendingDown,
  BarChart3,
  RefreshCw,
  AlertTriangle
} from 'lucide-react'

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ReferenceLine
} from 'recharts'

import { predictionApi } from '../api/predictions'

type Horizon = 1 | 5 | 10

type DataRecord = Record<string, unknown>

function asRecord(value: unknown): DataRecord {
  if (
    value &&
    typeof value === 'object' &&
    !Array.isArray(value)
  ) {
    return value as DataRecord
  }

  return {}
}

function numeric(value: unknown): number | null {
  if (
    typeof value === 'number' &&
    Number.isFinite(value)
  ) {
    return value
  }

  return null
}

function findMetric(
  data: DataRecord,
  ...keys: string[]
): number | null {
  for (const key of keys) {
    const value = numeric(data[key])

    if (value !== null) {
      return value
    }
  }

  return null
}

function formatMetric(
  value: unknown,
  suffix = ''
): string {
  const number = numeric(value)

  return number === null
    ? 'N/A'
    : `${number.toFixed(2)}${suffix}`
}

function formatLabel(value: string): string {
  return value
    .replace(/_/g, ' ')
    .replace(/\b\w/g, char => char.toUpperCase())
}

function MetricCard({
  title,
  value,
  description,
  icon: Icon
}: {
  title: string
  value: string
  description: string
  icon: typeof Activity
}) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">

      <div className="flex items-center justify-between gap-3">

        <p className="text-sm text-slate-400">
          {title}
        </p>

        <Icon
          size={21}
          className="text-blue-400"
        />

      </div>

      <p className="mt-4 text-3xl font-bold text-white">
        {value}
      </p>

      <p className="mt-2 text-xs text-slate-400">
        {description}
      </p>

    </div>
  )
}

function MetricTable({
  title,
  data
}: {
  title: string
  data: DataRecord
}) {

  const entries = Object.entries(data).filter(
    ([, value]) =>
      typeof value === 'number' ||
      typeof value === 'string' ||
      value === null
  )

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">

      <h2 className="mb-4 text-lg font-semibold text-white">
        {title}
      </h2>

      {entries.length === 0 ? (

        <p className="text-sm text-slate-400">
          No metrics available.
        </p>

      ) : (

        <div className="divide-y divide-slate-800">

          {entries.map(([key, value]) => (

            <div
              key={key}
              className="flex justify-between gap-4 py-3"
            >

              <span className="text-sm text-slate-400">
                {formatLabel(key)}
              </span>

              <span className="text-right text-sm font-medium text-white">

                {typeof value === 'number'
                  ? formatMetric(
                      value,
                      key.endsWith('_percent')
                        ? '%'
                        : ''
                    )
                  : String(value ?? 'N/A')}

              </span>

            </div>

          ))}

        </div>

      )}

    </section>
  )
}

export default function RiskAnalytics() {

  const [horizon, setHorizon] =
    useState<Horizon>(5)

  const riskQuery = useQuery({

    queryKey: ['risk-analysis', horizon],

    queryFn: () =>
      predictionApi.getRisk(horizon),

    staleTime: 60000,

    retry: 1

  })

  const raw = asRecord(riskQuery.data)

  const nested = asRecord(raw.data)

  const report =
    Object.keys(nested).length > 0
      ? nested
      : raw

  const strategy = asRecord(
    report.strategy_performance
  )

  const benchmark = asRecord(
    report.benchmark_performance
  )

  const relative = asRecord(
    report.relative_performance
  )

  const trades = asRecord(
    report.trade_analysis
  )

  const benchmarkInfo = asRecord(
    report.benchmark
  )

  const sharpe = findMetric(
    strategy,
    'sharpe_ratio'
  )

  const sortino = findMetric(
    strategy,
    'sortino_ratio'
  )

  const drawdown = findMetric(
    strategy,
    'maximum_drawdown_percent',
    'max_drawdown_percent'
  )

  const volatility = findMetric(
    strategy,
    'annualized_volatility_percent',
    'volatility_percent'
  )

  const beta = findMetric(
    relative,
    'beta'
  )

  const alpha = findMetric(
    relative,
    'annualized_alpha_percent',
    'alpha_percent'
  )

  const calmar = findMetric(
    strategy,
    'calmar_ratio'
  )

  const informationRatio = findMetric(
    relative,
    'information_ratio'
  )

  const returnComparison = [

    {
      metric: 'Total Return',
      strategy: findMetric(
        strategy,
        'total_return_percent'
      ),
      benchmark: findMetric(
        benchmark,
        'total_return_percent'
      )
    },

    {
      metric: 'CAGR',
      strategy: findMetric(
        strategy,
        'cagr_percent',
        'annualized_return_percent'
      ),
      benchmark: findMetric(
        benchmark,
        'cagr_percent',
        'annualized_return_percent'
      )
    },

    {
      metric: 'Volatility',
      strategy: volatility,
      benchmark: findMetric(
        benchmark,
        'annualized_volatility_percent',
        'volatility_percent'
      )
    },

    {
      metric: 'Max Drawdown',
      strategy: drawdown,
      benchmark: findMetric(
        benchmark,
        'maximum_drawdown_percent',
        'max_drawdown_percent'
      )
    }

  ].filter(
    item =>
      item.strategy !== null ||
      item.benchmark !== null
  )

  const ratioComparison = [

    {
      metric: 'Sharpe',
      strategy: sharpe,
      benchmark: findMetric(
        benchmark,
        'sharpe_ratio'
      )
    },

    {
      metric: 'Sortino',
      strategy: sortino,
      benchmark: findMetric(
        benchmark,
        'sortino_ratio'
      )
    },

    {
      metric: 'Calmar',
      strategy: calmar,
      benchmark: findMetric(
        benchmark,
        'calmar_ratio'
      )
    }

  ].filter(
    item =>
      item.strategy !== null ||
      item.benchmark !== null
  )

  const monthly = Array.isArray(
    report.monthly_returns
  )
    ? report.monthly_returns.map(asRecord)
    : []

  const monthlyData = monthly.map(
    (item, index) => ({

      month: String(
        item.month ??
        item.date ??
        index + 1
      ),

      strategy: findMetric(
        item,
        'strategy_return_percent',
        'strategy_return_pct',
        'strategy_return'
      ),

      benchmark: findMetric(
        item,
        'benchmark_return_percent',
        'benchmark_return_pct',
        'benchmark_return'
      )

    })
  )

  const tooltipStyle = {
    backgroundColor: '#0f172a',
    border: '1px solid #334155',
    borderRadius: 8,
    color: '#ffffff'
  }

  const hasReport =
    Object.keys(strategy).length > 0

  return (

    <div className="space-y-6">

      <header className="flex flex-wrap items-center justify-between gap-4">

        <div>

          <div className="flex items-center gap-3">

            <ShieldAlert
              size={30}
              className="text-blue-400"
            />

            <h1 className="text-3xl font-bold text-white">
              Risk Analytics
            </h1>

          </div>

          <p className="mt-2 text-slate-400">
            Risk-adjusted strategy performance and benchmark analysis.
          </p>

        </div>

        <button
          onClick={() => riskQuery.refetch()}
          disabled={riskQuery.isFetching}
          className="flex items-center gap-2 rounded-lg bg-slate-800 px-4 py-3 text-white disabled:opacity-50"
        >

          <RefreshCw
            size={17}
            className={
              riskQuery.isFetching
                ? 'animate-spin'
                : ''
            }
          />

          Refresh

        </button>

      </header>


      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">

        <p className="mb-3 text-sm text-slate-400">
          Prediction Horizon
        </p>

        <div className="flex flex-wrap gap-2">

          {([1, 5, 10] as const).map(value => (

            <button
              key={value}
              onClick={() => setHorizon(value)}
              className={`rounded-lg px-5 py-2 text-sm font-medium ${
                horizon === value
                  ? 'bg-blue-600 text-white'
                  : 'bg-slate-800 text-slate-400'
              }`}
            >

              {value} Day

            </button>

          ))}

        </div>

      </section>


      {riskQuery.isPending && (

        <div className="rounded-xl bg-slate-900 p-12 text-center text-slate-400">
          Loading risk analysis...
        </div>

      )}


      {riskQuery.isError && (

        <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-5">

          <div className="flex items-center gap-2 text-red-400">

            <AlertTriangle size={20} />

            Risk report unavailable

          </div>

          <p className="mt-2 text-sm text-slate-400">

            Verify that the backend is running
            and the risk report for the selected
            horizon has been generated.

          </p>

          <button
            onClick={() => riskQuery.refetch()}
            className="mt-4 rounded-lg bg-slate-800 px-4 py-2 text-white"
          >
            Retry
          </button>

        </div>

      )}


      {riskQuery.isSuccess && !hasReport && (

        <div className="rounded-xl border border-amber-500/30 bg-slate-900 p-5 text-amber-400">
          No compatible risk metrics found for this horizon.
        </div>

      )}


      {hasReport && (

        <>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

            <MetricCard
              title="Annualized Volatility"
              value={formatMetric(volatility, '%')}
              description="Annualized variability of daily returns"
              icon={Activity}
            />

            <MetricCard
              title="Maximum Drawdown"
              value={formatMetric(drawdown, '%')}
              description="Largest peak-to-trough decline"
              icon={TrendingDown}
            />

            <MetricCard
              title="Sharpe Ratio"
              value={formatMetric(sharpe)}
              description="Return relative to total volatility"
              icon={BarChart3}
            />

            <MetricCard
              title="Sortino Ratio"
              value={formatMetric(sortino)}
              description="Return relative to downside risk"
              icon={ShieldAlert}
            />

            <MetricCard
              title="Beta"
              value={formatMetric(beta)}
              description="Sensitivity to benchmark movements"
              icon={Activity}
            />

            <MetricCard
              title="Annualized Alpha"
              value={formatMetric(alpha, '%')}
              description="Estimated benchmark-adjusted return"
              icon={BarChart3}
            />

            <MetricCard
              title="Calmar Ratio"
              value={formatMetric(calmar)}
              description="Annualized return relative to drawdown"
              icon={TrendingDown}
            />

            <MetricCard
              title="Information Ratio"
              value={formatMetric(informationRatio)}
              description="Excess return relative to tracking error"
              icon={ShieldAlert}
            />

          </div>


          <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">

            <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">

              <h2 className="text-lg font-semibold text-white">
                Strategy vs Benchmark
              </h2>

              <p className="mt-1 text-xs text-slate-400">
                Percentage-based performance metrics
              </p>

              <div className="mt-5 h-80">

                <ResponsiveContainer
                  width="100%"
                  height="100%"
                >

                  <BarChart data={returnComparison}>

                    <CartesianGrid
                      stroke="#334155"
                      strokeDasharray="3 3"
                      vertical={false}
                    />

                    <XAxis
                      dataKey="metric"
                      tick={{
                        fill: '#94a3b8',
                        fontSize: 11
                      }}
                    />

                    <YAxis
                      tick={{
                        fill: '#94a3b8',
                        fontSize: 11
                      }}
                      tickFormatter={value => `${value}%`}
                    />

                    <Tooltip
                      contentStyle={tooltipStyle}
                    />

                    <Legend />

                    <ReferenceLine
                      y={0}
                      stroke="#94a3b8"
                    />

                    <Bar
                      dataKey="strategy"
                      name="ML Strategy"
                      fill="#3b82f6"
                      radius={[4, 4, 0, 0]}
                    />

                    <Bar
                      dataKey="benchmark"
                      name="Benchmark"
                      fill="#64748b"
                      radius={[4, 4, 0, 0]}
                    />

                  </BarChart>

                </ResponsiveContainer>

              </div>

            </section>


            <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">

              <h2 className="text-lg font-semibold text-white">
                Risk-Adjusted Returns
              </h2>

              <p className="mt-1 text-xs text-slate-400">
                Strategy and benchmark ratio comparison
              </p>

              <div className="mt-5 h-80">

                <ResponsiveContainer
                  width="100%"
                  height="100%"
                >

                  <BarChart data={ratioComparison}>

                    <CartesianGrid
                      stroke="#334155"
                      strokeDasharray="3 3"
                      vertical={false}
                    />

                    <XAxis
                      dataKey="metric"
                      tick={{ fill: '#94a3b8' }}
                    />

                    <YAxis
                      tick={{ fill: '#94a3b8' }}
                    />

                    <Tooltip
                      contentStyle={tooltipStyle}
                    />

                    <Legend />

                    <ReferenceLine
                      y={0}
                      stroke="#94a3b8"
                    />

                    <Bar
                      dataKey="strategy"
                      name="ML Strategy"
                      fill="#14b8a6"
                      radius={[4, 4, 0, 0]}
                    />

                    <Bar
                      dataKey="benchmark"
                      name="Benchmark"
                      fill="#64748b"
                      radius={[4, 4, 0, 0]}
                    />

                  </BarChart>

                </ResponsiveContainer>

              </div>

            </section>

          </div>


          {monthlyData.length > 0 && (

            <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">

              <h2 className="text-lg font-semibold text-white">
                Monthly Performance
              </h2>

              <div className="mt-5 h-80">

                <ResponsiveContainer
                  width="100%"
                  height="100%"
                >

                  <BarChart data={monthlyData}>

                    <CartesianGrid
                      stroke="#334155"
                      strokeDasharray="3 3"
                      vertical={false}
                    />

                    <XAxis
                      dataKey="month"
                      minTickGap={25}
                      tick={{
                        fill: '#94a3b8',
                        fontSize: 11
                      }}
                    />

                    <YAxis
                      tick={{ fill: '#94a3b8' }}
                      tickFormatter={value => `${value}%`}
                    />

                    <Tooltip
                      contentStyle={tooltipStyle}
                    />

                    <Legend />

                    <ReferenceLine
                      y={0}
                      stroke="#94a3b8"
                    />

                    <Bar
                      dataKey="strategy"
                      name="ML Strategy"
                      fill="#3b82f6"
                    />

                    <Bar
                      dataKey="benchmark"
                      name="Benchmark"
                      fill="#64748b"
                    />

                  </BarChart>

                </ResponsiveContainer>

              </div>

              <div className="mt-6 grid grid-cols-3 gap-2 sm:grid-cols-4 lg:grid-cols-6">

                {monthlyData.map((item, index) => (

                  <div
                    key={`${item.month}-${index}`}
                    className={`rounded-lg p-3 text-center ${
                      item.strategy === null
                        ? 'bg-slate-800 text-slate-400'
                        : item.strategy >= 0
                          ? 'bg-emerald-500/15 text-emerald-400'
                          : 'bg-red-500/15 text-red-400'
                    }`}
                  >

                    <p className="text-xs">
                      {item.month}
                    </p>

                    <p className="mt-2 font-bold">
                      {formatMetric(item.strategy, '%')}
                    </p>

                  </div>

                ))}

              </div>

            </section>

          )}


          <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">

            <MetricTable
              title="Strategy Performance"
              data={strategy}
            />

            <MetricTable
              title="Benchmark Performance"
              data={benchmark}
            />

            <MetricTable
              title="Relative Performance"
              data={relative}
            />

            <MetricTable
              title="Trade Analysis"
              data={trades}
            />

          </div>


          <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">

            <h2 className="text-lg font-semibold text-white">
              Benchmark Information
            </h2>

            <p className="mt-3 text-sm text-slate-400">

              Type: {formatLabel(
                String(benchmarkInfo.type ?? 'N/A')
              )}

            </p>

            <p className="mt-2 text-sm text-slate-400">

              Stock count: {String(
                benchmarkInfo.stock_count ?? 'N/A'
              )}

            </p>

            {Array.isArray(benchmarkInfo.symbols) && (

              <div className="mt-4 flex flex-wrap gap-2">

                {benchmarkInfo.symbols.map(
                  (symbol, index) => (

                    <span
                      key={index}
                      className="rounded-lg bg-slate-800 px-3 py-2 text-xs text-slate-300"
                    >
                      {String(symbol)}
                    </span>

                  )
                )}

              </div>

            )}

          </section>

        </>

      )}


      {riskQuery.isSuccess && (

        <details className="rounded-xl border border-slate-800 bg-slate-900 p-5">

          <summary className="cursor-pointer font-semibold text-white">
            Risk Methodology and Report Details
          </summary>

          <pre className="mt-4 max-h-96 overflow-auto whitespace-pre-wrap break-words text-xs text-slate-400">
            {JSON.stringify(
              report.assumptions ?? report,
              null,
              2
            )}
          </pre>

        </details>

      )}


      <footer className="rounded-xl border border-slate-800 bg-slate-900 p-4 text-xs leading-relaxed text-slate-400">

        Risk metrics are derived from historical
        strategy simulations. Backtested results
        do not guarantee future performance.
        Missing metrics are displayed as N/A.

      </footer>

    </div>

  )
}
