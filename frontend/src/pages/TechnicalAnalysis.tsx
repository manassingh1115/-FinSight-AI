
import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'

import {
  Search,
  TrendingUp,
  RefreshCw,
  Activity,
} from 'lucide-react'

import { analysisApi } from '../api/analysis'
import type { AnalysisPeriod } from '../api/analysis'

import { getApiError } from '../api/client'
import { flattenMetrics } from '../utils/analysis'

import ScoreGauge from '../components/ScoreGauge'
import IndicatorCard from '../components/IndicatorCard'
import IndicatorChart from '../components/IndicatorChart'
import SignalTable from '../components/SignalTable'
import LoadingState from '../components/LoadingState'
import ErrorState from '../components/ErrorState'

type Tab =
  | 'intelligence'
  | 'technical'
  | 'trend'
  | 'momentum'
  | 'volatility'
  | 'volume'
  | 'advanced'
  | 'signal'
  | 'fundamental'

const tabs: {
  key: Tab
  label: string
}[] = [
  { key: 'intelligence', label: 'Overview' },
  { key: 'technical', label: 'Technical' },
  { key: 'trend', label: 'Trend' },
  { key: 'momentum', label: 'Momentum' },
  { key: 'volatility', label: 'Volatility' },
  { key: 'volume', label: 'Volume' },
  { key: 'advanced', label: 'Advanced' },
  { key: 'signal', label: 'Signals' },
  { key: 'fundamental', label: 'Fundamentals' },
]

const popularStocks = [
  'TCS.NS',
  'RELIANCE.NS',
  'INFY.NS',
  'HDFCBANK.NS',
  'AAPL',
  'NVDA',
  'MSFT',
]

export default function TechnicalAnalysis() {

  const [params, setParams] = useSearchParams()

  const symbol = params.get('symbol') || 'TCS.NS'

  const [input, setInput] = useState('')

  const [period, setPeriod] =
    useState<AnalysisPeriod>('1y')

  const [tab, setTab] =
    useState<Tab>('intelligence')

  const report = useQuery({

    queryKey: [
      'financial-analysis',
      symbol,
      period,
      tab,
    ],

    queryFn: () => {

      switch (tab) {

        case 'intelligence':
          return analysisApi.getIntelligence(symbol, period)

        case 'technical':
          return analysisApi.getTechnical(symbol, period)

        case 'trend':
          return analysisApi.getTrend(symbol, period)

        case 'momentum':
          return analysisApi.getMomentum(symbol, period)

        case 'volatility':
          return analysisApi.getVolatility(symbol, period)

        case 'volume':
          return analysisApi.getVolume(symbol, period)

        case 'advanced':
          return analysisApi.getAdvanced(symbol, period)

        case 'signal':
          return analysisApi.getSignal(symbol, period)

        case 'fundamental':
          return analysisApi.getFundamental(symbol)

      }

    },

    staleTime: 300000,
    retry: false,

  })

  const history = useQuery({

    queryKey: [
      'historical-indicators',
      symbol,
      period,
    ],

    queryFn: () =>
      analysisApi.getIndicators(symbol, period, 250),

    enabled: tab === 'technical' || tab === 'momentum',

    staleTime: 300000,
    retry: false,

  })

  const metrics = flattenMetrics(report.data)

  const scores = metrics.filter((metric) =>

    /score/i.test(metric.label) &&
    typeof metric.value === 'number' &&
    Number.isFinite(metric.value) &&
    metric.value >= 0 &&
    metric.value <= 100

  )

  const numericMetrics = metrics.filter((metric) =>

    typeof metric.value === 'number' &&
    Number.isFinite(metric.value) &&
    !scores.some((score) => score.key === metric.key)

  )

  const selectStock = (stock: string) => {

    const value = stock.trim().toUpperCase()

    if (value) {
      setParams({ symbol: value })
      setInput('')
    }

  }

  return (
    <div className="space-y-6">

      <section className="flex flex-wrap items-center justify-between gap-4">

        <div>

          <div className="mb-2 flex items-center gap-2 text-sm text-blue-400">
            <TrendingUp size={20} />
            FINANCIAL INTELLIGENCE
          </div>

          <h1 className="text-3xl font-bold">
            Technical Analysis
          </h1>

          <p className="mt-2 text-sm text-slate-400">
            Technical indicators, market trends,
            fundamentals and financial intelligence.
          </p>

        </div>

        <button
          onClick={() => void report.refetch()}
          disabled={report.isFetching}
          className="flex items-center gap-2 rounded-lg border border-slate-700 px-4 py-2 text-sm hover:bg-slate-800 disabled:opacity-50"
        >

          <RefreshCw
            size={17}
            className={
              report.isFetching ? 'animate-spin' : ''
            }
          />

          Refresh

        </button>

      </section>

      <form
        onSubmit={(event) => {
          event.preventDefault()
          selectStock(input)
        }}
        className="flex flex-wrap gap-3"
      >

        <div className="flex min-w-48 flex-1 items-center gap-3 rounded-xl border border-slate-800 bg-[#101827] px-4">

          <Search size={20} className="text-slate-500" />

          <input
            value={input}
            onChange={(event) =>
              setInput(event.target.value)
            }
            placeholder="Enter stock symbol..."
            aria-label="Stock symbol"
            className="w-full bg-transparent py-3 outline-none"
          />

        </div>

        <select
          value={period}
          onChange={(event) =>
            setPeriod(event.target.value as AnalysisPeriod)
          }
          aria-label="Analysis period"
          className="rounded-xl border border-slate-800 bg-[#101827] px-4 py-3 text-sm"
        >

          <option value="6mo">6 Months</option>
          <option value="1y">1 Year</option>
          <option value="2y">2 Years</option>
          <option value="5y">5 Years</option>

        </select>

        <button
          type="submit"
          className="rounded-xl bg-blue-600 px-6 py-3 text-sm font-medium hover:bg-blue-500"
        >
          Analyze
        </button>

      </form>

      <div className="flex flex-wrap gap-2">

        {popularStocks.map((stock) => (

          <button
            key={stock}
            onClick={() => selectStock(stock)}
            className={`rounded-lg border px-3 py-2 text-xs ${
              stock === symbol
                ? 'border-blue-500 bg-blue-500/10 text-blue-400'
                : 'border-slate-800 text-slate-400 hover:bg-slate-800'
            }`}
          >
            {stock}
          </button>

        ))}

      </div>

      <section className="rounded-xl border border-slate-800 bg-[#101827] p-5">

        <div className="flex items-center gap-3">

          <div className="rounded-xl bg-blue-500/10 p-3 text-blue-400">
            <Activity size={25} />
          </div>

          <div>

            <h2 className="text-xl font-bold">
              {symbol}
            </h2>

            <p className="mt-1 text-xs text-slate-500">
              Financial Analysis Workspace
            </p>

          </div>

        </div>

      </section>

      <div className="flex gap-2 overflow-x-auto border-b border-slate-800 pb-3">

        {tabs.map((item) => (

          <button
            key={item.key}
            onClick={() => setTab(item.key)}
            className={`whitespace-nowrap rounded-lg px-4 py-2.5 text-sm ${
              tab === item.key
                ? 'bg-blue-600 text-white'
                : 'text-slate-400 hover:bg-slate-800'
            }`}
          >

            {item.label}

          </button>

        ))}

      </div>

      {report.isLoading && (

        <LoadingState
          message={`Analyzing ${symbol}...`}
        />

      )}

      {report.isError && (

        <ErrorState
          message={getApiError(report.error)}
          onRetry={() => void report.refetch()}
        />

      )}

      {report.data && !report.isError && (

        <>

          {scores.length > 0 && (

            <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">

              {scores.map((score) => (

                <ScoreGauge
                  key={score.key}
                  title={score.label}
                  score={Number(score.value)}
                />

              ))}

            </section>

          )}

          {numericMetrics.length > 0 && (

            <section>

              <h2 className="mb-4 text-lg font-semibold">
                Key Financial Metrics
              </h2>

              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">

                {numericMetrics.slice(0, 16).map((metric) => (

                  <IndicatorCard
                    key={metric.key}
                    label={metric.label}
                    value={metric.value}
                    description={metric.key}
                  />

                ))}

              </div>

            </section>

          )}

          {(tab === 'technical' || tab === 'momentum') && (

            <>

              {history.isLoading && (

                <LoadingState
                  message="Loading historical indicators..."
                />

              )}

              {history.isError && (

                <ErrorState
                  message={getApiError(history.error)}
                  onRetry={() => void history.refetch()}
                />

              )}

              {history.data && !history.isError && (

                <IndicatorChart data={history.data.data} />

              )}

            </>

          )}

          <SignalTable
            title={
              `${tabs.find((item) => item.key === tab)?.label ?? 'Financial'} Analysis Report`
            }
            data={report.data}
          />

          <details className="rounded-xl border border-slate-800 bg-[#101827] p-5">

            <summary className="cursor-pointer text-sm text-slate-400">
              View Raw API Response
            </summary>

            <pre className="mt-4 max-h-96 overflow-auto text-xs text-slate-400">
              {JSON.stringify(report.data, null, 2)}
            </pre>

          </details>

        </>

      )}

      <p className="text-xs leading-relaxed text-slate-500">
        Technical indicators and financial scores are
        analytical outputs for research and educational
        purposes. They do not guarantee future returns.
      </p>

    </div>
  )
}
