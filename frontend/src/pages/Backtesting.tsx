
import { useState } from 'react'

import { useQuery } from '@tanstack/react-query'

import {
  Activity,
  Download,
  RefreshCw,
  AlertTriangle,
  ChevronLeft,
  ChevronRight
} from 'lucide-react'

import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ReferenceLine,
  Cell
} from 'recharts'

import { backtestingApi } from '../api/backtesting'

import type {
  BacktestHorizon,
  TradeOutcome
} from '../api/backtesting'


type Tab = 'overview' | 'trades' | 'stocks'

type ChartMode = 'equity' | 'returns' | 'drawdown'

const PAGE_SIZE = 20

const PANEL =
  'rounded-xl border border-slate-800 bg-slate-900 p-5'

const BUTTON =
  'rounded-lg bg-slate-800 px-4 py-2 text-sm text-white disabled:opacity-40'

const tooltipStyle = {
  backgroundColor: '#0f172a',
  border: '1px solid #334155',
  borderRadius: 8,
  color: '#ffffff'
}


function money(value: unknown): string {

  if (
    typeof value !== 'number' ||
    !Number.isFinite(value)
  ) {
    return 'N/A'
  }

  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2
  }).format(value)
}


function number(value: unknown): string {

  return typeof value === 'number' &&
    Number.isFinite(value)
      ? value.toLocaleString('en-IN', {
          maximumFractionDigits: 2
        })
      : 'N/A'
}


function percent(value: unknown): string {

  return typeof value === 'number' &&
    Number.isFinite(value)
      ? `${value.toFixed(2)}%`
      : 'N/A'
}


function profitColor(value: unknown): string {

  if (
    typeof value !== 'number' ||
    !Number.isFinite(value)
  ) {
    return 'text-slate-400'
  }

  return value > 0
    ? 'text-emerald-400'
    : value < 0
      ? 'text-red-400'
      : 'text-white'
}


function label(value: string): string {

  return value
    .replace(/_/g, ' ')
    .replace(/\b\w/g, char => char.toUpperCase())
}


function MetricCard({
  title,
  value,
  color = 'text-white'
}: {
  title: string
  value: string
  color?: string
}) {

  return (

    <div className={PANEL}>

      <p className="text-sm text-slate-400">
        {title}
      </p>

      <p className={`mt-3 text-2xl font-bold ${color}`}>
        {value}
      </p>

    </div>

  )
}


function ErrorPanel({
  message,
  onRetry
}: {
  message: string
  onRetry: () => void
}) {

  return (

    <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-5">

      <div className="flex items-center gap-2 text-red-400">

        <AlertTriangle size={20} />

        {message}

      </div>

      <button
        onClick={onRetry}
        className={`${BUTTON} mt-4`}
      >
        Retry
      </button>

    </div>

  )
}


export default function Backtesting() {

  const [horizon, setHorizon] =
    useState<BacktestHorizon>(5)

  const [tab, setTab] =
    useState<Tab>('overview')

  const [chartMode, setChartMode] =
    useState<ChartMode>('equity')

  const [outcome, setOutcome] =
    useState<TradeOutcome>('all')

  const [symbol, setSymbol] =
    useState('')

  const [page, setPage] =
    useState(0)

  const [exporting, setExporting] =
    useState(false)

  const [exportError, setExportError] =
    useState('')


  const statusQuery = useQuery({

    queryKey: ['backtest-status'],

    queryFn: backtestingApi.getStatus,

    staleTime: 60000

  })


  const reportQuery = useQuery({

    queryKey: ['backtest-report', horizon],

    queryFn: () =>
      backtestingApi.getReport(horizon),

    retry: false,

    staleTime: 60000

  })


  const equityQuery = useQuery({

    queryKey: ['backtest-equity', horizon],

    queryFn: () =>
      backtestingApi.getEquity(horizon),

    enabled: tab === 'overview',

    retry: false,

    staleTime: 60000

  })


  const stockQuery = useQuery({

    queryKey: ['backtest-stocks', horizon],

    queryFn: () =>
      backtestingApi.getStocks(horizon),

    enabled: tab === 'stocks' || tab === 'trades',

    retry: false,

    staleTime: 60000

  })


  const tradeQuery = useQuery({

    queryKey: [
      'backtest-trades',
      horizon,
      outcome,
      symbol,
      page
    ],

    queryFn: () =>
      backtestingApi.getTrades(
        horizon,
        outcome,
        symbol,
        page * PAGE_SIZE,
        PAGE_SIZE
      ),

    enabled: tab === 'trades',

    retry: false,

    staleTime: 60000

  })


  const report = reportQuery.data

  const metrics = report?.metrics

  const equity = equityQuery.data?.data ?? []

  const stocks = stockQuery.data?.data ?? []

  const trades = tradeQuery.data?.data ?? []

  const filteredTrades =
    tradeQuery.data?.filtered_trades ?? 0

  const totalPages = Math.max(
    1,
    Math.ceil(filteredTrades / PAGE_SIZE)
  )

  const fetching =
    reportQuery.isFetching ||
    equityQuery.isFetching ||
    tradeQuery.isFetching ||
    stockQuery.isFetching ||
    statusQuery.isFetching


  function changeHorizon(value: BacktestHorizon) {

    setHorizon(value)

    setPage(0)

    setSymbol('')

    setOutcome('all')

    setExportError('')

  }


  async function refresh() {

    await Promise.all([

      statusQuery.refetch(),

      reportQuery.refetch(),

      ...(tab === 'overview'
        ? [equityQuery.refetch()]
        : []),

      ...(tab === 'trades'
        ? [
            tradeQuery.refetch(),
            stockQuery.refetch()
          ]
        : []),

      ...(tab === 'stocks'
        ? [stockQuery.refetch()]
        : [])

    ])

  }


  async function exportTrades() {

    setExporting(true)

    setExportError('')

    try {

      await backtestingApi.exportTrades(horizon)

    } catch {

      setExportError(
        'Unable to download the trade report.'
      )

    } finally {

      setExporting(false)

    }

  }


  return (

    <div className="space-y-6">

      <header className="flex flex-wrap items-center justify-between gap-4">

        <div>

          <div className="flex items-center gap-3">

            <Activity
              size={30}
              className="text-blue-400"
            />

            <h1 className="text-3xl font-bold text-white">
              Strategy Backtesting
            </h1>

          </div>

          <p className="mt-2 text-slate-400">
            Evaluate historical ML strategy performance,
            execution costs and trading results.
          </p>

        </div>

        <div className="flex flex-wrap gap-2">

          <button
            onClick={refresh}
            disabled={fetching}
            className={`${BUTTON} flex items-center gap-2`}
          >

            <RefreshCw
              size={16}
              className={fetching ? 'animate-spin' : ''}
            />

            Refresh

          </button>

          <button
            onClick={exportTrades}
            disabled={exporting || !report}
            className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm text-white disabled:opacity-40"
          >

            <Download size={16} />

            {exporting
              ? 'Exporting...'
              : 'Export All Trades'}

          </button>

        </div>

      </header>


      {exportError && (

        <p role="alert" className="text-red-400">
          {exportError}
        </p>

      )}


      <section className={PANEL}>

        <p className="mb-3 text-sm text-slate-400">
          Prediction Horizon
        </p>

        <div className="flex flex-wrap gap-2">

          {([1, 5, 10] as const).map(value => {

            const availability =
              statusQuery.data?.horizons.find(
                item => item.horizon === value
              )

            return (

              <button
                key={value}
                onClick={() => changeHorizon(value)}
                className={`rounded-lg px-5 py-3 text-sm ${
                  horizon === value
                    ? 'bg-blue-600 text-white'
                    : 'bg-slate-800 text-slate-300'
                }`}
              >

                {value} Day

                <span className="ml-2 text-xs">

                  {availability
                    ? availability.available
                      ? '●'
                      : 'Unavailable'
                    : ''}

                </span>

              </button>

            )

          })}

        </div>

      </section>


      {reportQuery.isPending && (

        <div className={`${PANEL} text-center text-slate-400`}>
          Loading backtesting report...
        </div>

      )}


      {reportQuery.isError && (

        <ErrorPanel
          message="Backtesting report unavailable for this horizon."
          onRetry={() => reportQuery.refetch()}
        />

      )}


      {metrics && (

        <>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

            <MetricCard
              title="Initial Capital"
              value={money(metrics.initial_capital)}
            />

            <MetricCard
              title="Final Capital"
              value={money(metrics.final_capital)}
            />

            <MetricCard
              title="Total Return"
              value={percent(metrics.total_return_percent)}
              color={profitColor(metrics.total_return_percent)}
            />

            <MetricCard
              title="Net Profit / Loss"
              value={money(metrics.net_profit)}
              color={profitColor(metrics.net_profit)}
            />

            <MetricCard
              title="Total Trades"
              value={number(metrics.total_trades)}
            />

            <MetricCard
              title="Win Rate"
              value={percent(metrics.win_rate_percent)}
            />

            <MetricCard
              title="Maximum Drawdown"
              value={percent(metrics.maximum_drawdown_percent)}
              color="text-red-400"
            />

            <MetricCard
              title="Sharpe Ratio"
              value={number(metrics.sharpe_ratio)}
            />

          </div>


          {metrics.total_return_percent < 0 && (

            <div className="flex gap-3 rounded-xl border border-amber-500/30 bg-amber-500/10 p-4">

              <AlertTriangle
                size={20}
                className="shrink-0 text-amber-400"
              />

              <p className="text-sm text-amber-400">

                This strategy produced a negative historical
                return after simulated trading costs.
                Results are displayed without modification.

              </p>

            </div>

          )}

        </>

      )}


      <div className="flex flex-wrap gap-2 rounded-xl border border-slate-800 bg-slate-900 p-2">

        {([
          ['overview', 'Performance Overview'],
          ['trades', 'Trade Ledger'],
          ['stocks', 'Stock Performance']
        ] as const).map(([value, title]) => (

          <button
            key={value}
            onClick={() => setTab(value)}
            className={`rounded-lg px-5 py-3 text-sm font-medium ${
              tab === value
                ? 'bg-blue-600 text-white'
                : 'text-slate-400 hover:bg-slate-800'
            }`}
          >

            {title}

          </button>

        ))}

      </div>


      {tab === 'overview' && (

        <div className="space-y-5">

          <section className={PANEL}>

            <div className="flex flex-wrap items-center justify-between gap-3">

              <h2 className="text-xl font-semibold text-white">
                Historical Strategy Performance
              </h2>

              <div className="flex flex-wrap gap-2">

                {([
                  ['equity', 'Equity'],
                  ['returns', 'Returns'],
                  ['drawdown', 'Drawdown']
                ] as const).map(([value, title]) => (

                  <button
                    key={value}
                    onClick={() => setChartMode(value)}
                    className={`rounded-lg px-3 py-2 text-sm ${
                      chartMode === value
                        ? 'bg-blue-600 text-white'
                        : 'bg-slate-800 text-slate-400'
                    }`}
                  >

                    {title}

                  </button>

                ))}

              </div>

            </div>


            {equityQuery.isPending && (

              <p className="py-20 text-center text-slate-400">
                Loading equity history...
              </p>

            )}


            {equityQuery.isError && (

              <ErrorPanel
                message="Equity history unavailable."
                onRetry={() => equityQuery.refetch()}
              />

            )}


            {equity.length > 0 && (

              <div className="mt-6 h-96">

                <ResponsiveContainer
                  width="100%"
                  height="100%"
                >

                  <AreaChart data={equity}>

                    <CartesianGrid
                      stroke="#334155"
                      strokeDasharray="3 3"
                      vertical={false}
                    />

                    <XAxis
                      dataKey="date"
                      minTickGap={40}
                      tick={{
                        fill: '#94a3b8',
                        fontSize: 11
                      }}
                    />

                    <YAxis
                      width={90}
                      tick={{
                        fill: '#94a3b8',
                        fontSize: 11
                      }}
                      tickFormatter={value =>
                        chartMode === 'equity'
                          ? money(Number(value))
                          : percent(Number(value))
                      }
                    />

                    <Tooltip
                      contentStyle={tooltipStyle}
                      itemStyle={{ color: '#ffffff' }}
                      formatter={value =>
                        chartMode === 'equity'
                          ? money(Number(value))
                          : percent(Number(value))
                      }
                    />

                    <Legend />

                    {chartMode !== 'equity' && (

                      <ReferenceLine
                        y={0}
                        stroke="#94a3b8"
                        strokeDasharray="5 5"
                      />

                    )}

                    <Area
                      type="linear"
                      dataKey={
                        chartMode === 'equity'
                          ? 'equity'
                          : chartMode === 'returns'
                            ? 'cumulative_return_percent'
                            : 'drawdown_percent'
                      }
                      name={
                        chartMode === 'equity'
                          ? 'Portfolio Equity'
                          : chartMode === 'returns'
                            ? 'Cumulative Return'
                            : 'Drawdown'
                      }
                      stroke={
                        chartMode === 'drawdown'
                          ? '#ef4444'
                          : '#3b82f6'
                      }
                      fill={
                        chartMode === 'drawdown'
                          ? '#ef4444'
                          : '#3b82f6'
                      }
                      fillOpacity={0.15}
                      strokeWidth={2}
                      isAnimationActive={false}
                    />

                  </AreaChart>

                </ResponsiveContainer>

              </div>

            )}

            <p className="mt-3 text-xs text-slate-400">
              {equityQuery.data?.methodology}
            </p>

          </section>


          {equity.length > 0 && (

            <section className={PANEL}>

              <h2 className="text-xl font-semibold text-white">
                Capital Utilization
              </h2>

              <p className="mt-2 text-sm text-slate-400">
                Available cash versus invested capital
              </p>

              <div className="mt-5 h-80">

                <ResponsiveContainer
                  width="100%"
                  height="100%"
                >

                  <LineChart data={equity}>

                    <CartesianGrid
                      stroke="#334155"
                      strokeDasharray="3 3"
                    />

                    <XAxis
                      dataKey="date"
                      minTickGap={40}
                      tick={{ fill: '#94a3b8', fontSize: 11 }}
                    />

                    <YAxis
                      width={90}
                      tick={{ fill: '#94a3b8', fontSize: 11 }}
                      tickFormatter={value => money(Number(value))}
                    />

                    <Tooltip
                      contentStyle={tooltipStyle}
                      formatter={value => money(Number(value))}
                    />

                    <Legend />

                    <Line
                      type="linear"
                      dataKey="cash"
                      name="Available Cash"
                      stroke="#14b8a6"
                      strokeWidth={2}
                      dot={false}
                    />

                    <Line
                      type="linear"
                      dataKey="invested_value"
                      name="Invested Capital"
                      stroke="#8b5cf6"
                      strokeWidth={2}
                      dot={false}
                    />

                  </LineChart>

                </ResponsiveContainer>

              </div>

            </section>

          )}


          {metrics && (

            <section className={PANEL}>

              <h2 className="text-xl font-semibold text-white">
                Trading Costs and Execution
              </h2>

              <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

                <MetricCard
                  title="Transaction Costs"
                  value={money(metrics.total_transaction_costs)}
                />

                <MetricCard
                  title="Slippage Costs"
                  value={money(metrics.total_slippage_costs)}
                />

                <MetricCard
                  title="Winning Trades"
                  value={number(metrics.winning_trades)}
                  color="text-emerald-400"
                />

                <MetricCard
                  title="Annualized Volatility"
                  value={percent(metrics.annualized_volatility_percent)}
                />

              </div>

            </section>

          )}


          {report && (

            <section className={PANEL}>

              <h2 className="text-xl font-semibold text-white">
                Strategy Configuration
              </h2>

              <div className="mt-4 divide-y divide-slate-800">

                {Object.entries(
                  report.configuration ?? {}
                ).map(([key, value]) => (

                  <div
                    key={key}
                    className="flex justify-between gap-4 py-3"
                  >

                    <span className="text-sm text-slate-400">
                      {label(key)}
                    </span>

                    <span className="text-right text-sm text-white">

                      {typeof value === 'object'
                        ? JSON.stringify(value)
                        : String(value)}

                    </span>

                  </div>

                ))}

              </div>

            </section>

          )}

        </div>

      )}


      {tab === 'trades' && (

        <section className={PANEL}>

          <h2 className="text-xl font-semibold text-white">
            Historical Trade Ledger
          </h2>

          <div className="my-5 flex flex-wrap gap-3">

            <select
              aria-label="Filter stock"
              value={symbol}
              onChange={event => {
                setSymbol(event.target.value)
                setPage(0)
              }}
              className="rounded-lg border border-slate-700 bg-slate-950 px-4 py-2 text-white"
            >

              <option value="">All Stocks</option>

              {stocks.map(item => (

                <option
                  key={item.symbol}
                  value={item.symbol}
                >

                  {item.symbol}

                </option>

              ))}

            </select>

            <select
              aria-label="Filter trade outcome"
              value={outcome}
              onChange={event => {
                setOutcome(event.target.value as TradeOutcome)
                setPage(0)
              }}
              className="rounded-lg border border-slate-700 bg-slate-950 px-4 py-2 text-white"
            >

              <option value="all">All Trades</option>

              <option value="winning">Winning Trades</option>

              <option value="losing">Losing Trades</option>

              <option value="breakeven">Breakeven Trades</option>

            </select>

          </div>


          {tradeQuery.isPending && (

            <p className="py-10 text-center text-slate-400">
              Loading trades...
            </p>

          )}


          {tradeQuery.isError && (

            <ErrorPanel
              message="Unable to retrieve trade history."
              onRetry={() => tradeQuery.refetch()}
            />

          )}


          {tradeQuery.isSuccess && (

            <>

              <p className="mb-4 text-sm text-slate-400">

                {filteredTrades} matching trades

              </p>

              <div className="overflow-x-auto">

                <table className="w-full whitespace-nowrap text-left text-sm">

                  <thead className="border-b border-slate-700 text-slate-400">

                    <tr>

                      {[
                        'Symbol',
                        'Entry Date',
                        'Exit Date',
                        'Quantity',
                        'Entry Price',
                        'Exit Price',
                        'Probability',
                        'Net P&L',
                        'Return',
                        'Fees',
                        'Slippage'
                      ].map(title => (

                        <th
                          key={title}
                          className="px-4 py-3 font-medium"
                        >

                          {title}

                        </th>

                      ))}

                    </tr>

                  </thead>

                  <tbody className="divide-y divide-slate-800">

                    {trades.map((trade, index) => (

                      <tr
                        key={`${trade.symbol}-${trade.entry_date}-${index}`}
                        className="text-slate-300 hover:bg-slate-800/40"
                      >

                        <td className="px-4 py-4 font-medium text-white">
                          {trade.symbol}
                        </td>

                        <td className="px-4 py-4">
                          {trade.entry_date}
                        </td>

                        <td className="px-4 py-4">
                          {trade.exit_date}
                        </td>

                        <td className="px-4 py-4">
                          {number(trade.quantity)}
                        </td>

                        <td className="px-4 py-4">
                          {money(trade.entry_price)}
                        </td>

                        <td className="px-4 py-4">
                          {money(trade.exit_price)}
                        </td>

                        <td className="px-4 py-4">
                          {typeof trade.probability === 'number'
                            ? percent(trade.probability * 100)
                            : 'N/A'}
                        </td>

                        <td className={`px-4 py-4 font-medium ${profitColor(trade.net_profit)}`}>
                          {money(trade.net_profit)}
                        </td>

                        <td className={`px-4 py-4 ${profitColor(trade.return_percent)}`}>
                          {percent(trade.return_percent)}
                        </td>

                        <td className="px-4 py-4">
                          {money(trade.fees)}
                        </td>

                        <td className="px-4 py-4">
                          {money(trade.slippage_cost)}
                        </td>

                      </tr>

                    ))}

                  </tbody>

                </table>

                {trades.length === 0 && (

                  <p className="py-12 text-center text-slate-400">
                    No trades match the selected filters.
                  </p>

                )}

              </div>


              <div className="mt-5 flex flex-wrap items-center justify-between gap-3">

                <p className="text-sm text-slate-400">

                  Page {page + 1} of {totalPages}

                </p>

                <div className="flex gap-2">

                  <button
                    onClick={() =>
                      setPage(previous => Math.max(0, previous - 1))
                    }
                    disabled={page === 0}
                    className={BUTTON}
                  >

                    <ChevronLeft size={18} />

                  </button>

                  <button
                    onClick={() =>
                      setPage(previous => previous + 1)
                    }
                    disabled={page + 1 >= totalPages}
                    className={BUTTON}
                  >

                    <ChevronRight size={18} />

                  </button>

                </div>

              </div>

            </>

          )}

        </section>

      )}


      {tab === 'stocks' && (

        <div className="space-y-5">

          {stockQuery.isPending && (

            <div className={`${PANEL} text-center text-slate-400`}>
              Loading stock performance...
            </div>

          )}


          {stockQuery.isError && (

            <ErrorPanel
              message="Stock performance unavailable."
              onRetry={() => stockQuery.refetch()}
            />

          )}


          {stockQuery.isSuccess && stocks.length === 0 && (

            <div className={`${PANEL} text-center text-slate-400`}>
              No stock trades available for this horizon.
            </div>

          )}


          {stocks.length > 0 && (

            <>

              <section className={PANEL}>

                <h2 className="text-xl font-semibold text-white">
                  Stock-wise Net Profit / Loss
                </h2>

                <div
                  className="mt-5"
                  style={{
                    height: Math.max(320, stocks.length * 42)
                  }}
                >

                  <ResponsiveContainer
                    width="100%"
                    height="100%"
                  >

                    <BarChart
                      data={stocks}
                      layout="vertical"
                    >

                      <CartesianGrid
                        stroke="#334155"
                        strokeDasharray="3 3"
                      />

                      <XAxis
                        type="number"
                        tick={{ fill: '#94a3b8', fontSize: 11 }}
                        tickFormatter={value => money(Number(value))}
                      />

                      <YAxis
                        type="category"
                        dataKey="symbol"
                        width={110}
                        tick={{ fill: '#94a3b8', fontSize: 11 }}
                      />

                      <Tooltip
                        contentStyle={tooltipStyle}
                        formatter={value => money(Number(value))}
                      />

                      <ReferenceLine
                        x={0}
                        stroke="#94a3b8"
                      />

                      <Bar
                        dataKey="net_profit"
                        name="Net Profit / Loss"
                      >

                        {stocks.map(item => (

                          <Cell
                            key={item.symbol}
                            fill={
                              item.net_profit >= 0
                                ? '#10b981'
                                : '#ef4444'
                            }
                          />

                        ))}

                      </Bar>

                    </BarChart>

                  </ResponsiveContainer>

                </div>

              </section>


              <section className={PANEL}>

                <h2 className="text-xl font-semibold text-white">
                  Stock Performance Rankings
                </h2>

                <div className="mt-5 overflow-x-auto">

                  <table className="w-full whitespace-nowrap text-left text-sm">

                    <thead className="border-b border-slate-700 text-slate-400">

                      <tr>

                        {[
                          'Rank',
                          'Stock',
                          'Trades',
                          'Wins',
                          'Losses',
                          'Win Rate',
                          'Net P&L',
                          'Avg Trade Return'
                        ].map(title => (

                          <th
                            key={title}
                            className="px-4 py-3 font-medium"
                          >

                            {title}

                          </th>

                        ))}

                      </tr>

                    </thead>

                    <tbody className="divide-y divide-slate-800 text-slate-300">

                      {stocks.map((item, index) => (

                        <tr key={item.symbol}>

                          <td className="px-4 py-4">
                            {index + 1}
                          </td>

                          <td className="px-4 py-4 font-medium text-white">
                            {item.symbol}
                          </td>

                          <td className="px-4 py-4">
                            {item.total_trades}
                          </td>

                          <td className="px-4 py-4 text-emerald-400">
                            {item.winning_trades}
                          </td>

                          <td className="px-4 py-4 text-red-400">
                            {item.losing_trades}
                          </td>

                          <td className="px-4 py-4">
                            {percent(item.win_rate_percent)}
                          </td>

                          <td className={`px-4 py-4 ${profitColor(item.net_profit)}`}>
                            {money(item.net_profit)}
                          </td>

                          <td className={`px-4 py-4 ${profitColor(item.average_trade_return_percent)}`}>
                            {percent(item.average_trade_return_percent)}
                          </td>

                        </tr>

                      ))}

                    </tbody>

                  </table>

                </div>

              </section>

            </>

          )}

        </div>

      )}


      <footer className={`${PANEL} text-xs leading-relaxed text-slate-400`}>

        Historical strategy simulation for educational
        and analytical purposes. Backtested performance
        does not guarantee future returns. Trading costs
        and execution assumptions are based on the saved
        simulation configuration.

      </footer>

    </div>

  )

}
