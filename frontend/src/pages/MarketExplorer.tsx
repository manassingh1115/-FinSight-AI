
import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'

import {
  Search,
  ChartCandlestick,
  RefreshCw,
  TrendingUp,
  TrendingDown,
} from 'lucide-react'

import { marketApi } from '../api/market'
import type { MarketPeriod } from '../api/market'

import { getApiError } from '../api/client'

import CandlestickChart from '../components/CandlestickChart'
import LoadingState from '../components/LoadingState'
import ErrorState from '../components/ErrorState'

const periods: {
  label: string
  value: MarketPeriod
}[] = [
  { label: '1M', value: '1mo' },
  { label: '3M', value: '3mo' },
  { label: '6M', value: '6mo' },
  { label: '1Y', value: '1y' },
  { label: '2Y', value: '2y' },
  { label: '5Y', value: '5y' },
]

const popularStocks = [
  'RELIANCE.NS',
  'TCS.NS',
  'INFY.NS',
  'HDFCBANK.NS',
  'AAPL',
  'NVDA',
  'MSFT',
  'TSLA',
]

function formatPrice(
  value: number | null,
  currency: string | null
) {

  if (value === null) return 'N/A'

  if (!currency) return value.toFixed(2)

  try {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency,
      maximumFractionDigits: 2,
    }).format(value)
  } catch {
    return value.toFixed(2)
  }
}

export default function MarketExplorer() {

  const [params, setParams] = useSearchParams()

  const symbol =
    params.get('symbol') || 'RELIANCE.NS'

  const [input, setInput] = useState('')

  const [period, setPeriod] =
    useState<MarketPeriod>('6mo')

  const {
    data,
    isLoading,
    isError,
    error,
    refetch,
    isFetching,
  } = useQuery({
    queryKey: ['market-history', symbol, period],
    queryFn: () =>
      marketApi.getHistory(symbol, period),
    staleTime: 60000,
    retry: false,
  })

  const selectStock = (stock: string) => {

    const value = stock.trim().toUpperCase()

    if (value) {
      setParams({ symbol: value })
      setInput('')
    }
  }

  return (
    <div className="space-y-6">

      <section>
        <div className="mb-2 flex items-center gap-2 text-sm text-blue-400">
          <ChartCandlestick size={20} />
          MARKET INTELLIGENCE
        </div>

        <h1 className="text-3xl font-bold">
          Market Explorer
        </h1>

        <p className="mt-2 text-sm text-slate-400">
          Explore stock prices, historical movements
          and trading volume.
        </p>
      </section>

      <form
        onSubmit={(event) => {
          event.preventDefault()
          selectStock(input)
        }}
        className="flex gap-3"
      >
        <div className="flex flex-1 items-center gap-3 rounded-xl border border-slate-800 bg-[#101827] px-4">

          <Search
            size={20}
            className="text-slate-500"
          />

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

        <button
          type="submit"
          className="rounded-xl bg-blue-600 px-6 py-3 text-sm font-medium hover:bg-blue-500"
        >
          Search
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

      {isLoading && (
        <LoadingState
          message="Fetching market data..."
        />
      )}

      {isError && (
        <ErrorState
          message={getApiError(error)}
          onRetry={() => void refetch()}
        />
      )}

      {data && !isError && (
        <>

          <section className="rounded-xl border border-slate-800 bg-[#101827] p-6">

            <div className="flex flex-wrap items-center justify-between gap-4">

              <div>
                <p className="text-sm text-slate-400">
                  {data.symbol}
                </p>

                <h2 className="mt-2 text-4xl font-bold">
                  {formatPrice(
                    data.price,
                    data.currency
                  )}
                </h2>

                {data.change_percent !== null && (
                  <div className={`mt-3 flex items-center gap-2 text-sm ${
                    data.change_percent >= 0
                      ? 'text-emerald-400'
                      : 'text-red-400'
                  }`}>

                    {data.change_percent >= 0
                      ? <TrendingUp size={18} />
                      : <TrendingDown size={18} />}

                    {data.change_percent >= 0
                      ? '+'
                      : ''}

                    {data.change_percent.toFixed(2)}%

                    <span className="text-slate-500">
                      vs previous close
                    </span>

                  </div>
                )}
              </div>

              <button
                onClick={() => void refetch()}
                disabled={isFetching}
                className="flex items-center gap-2 rounded-lg border border-slate-700 px-4 py-2 text-sm disabled:opacity-50"
              >
                <RefreshCw
                  size={16}
                  className={
                    isFetching ? 'animate-spin' : ''
                  }
                />
                Refresh
              </button>

            </div>

            <p className="mt-4 text-xs text-slate-500">
              Latest adjusted daily price:
              {' '}{data.last_updated}
            </p>

          </section>

          <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">

            {[
              {
                label: 'Open',
                value: formatPrice(
                  data.open,
                  data.currency
                ),
              },
              {
                label: 'Day High',
                value: formatPrice(
                  data.high,
                  data.currency
                ),
              },
              {
                label: 'Day Low',
                value: formatPrice(
                  data.low,
                  data.currency
                ),
              },
              {
                label: 'Volume',
                value:
                  data.volume?.toLocaleString('en-IN')
                  ?? 'N/A',
              },
            ].map((metric) => (

              <div
                key={metric.label}
                className="rounded-xl border border-slate-800 bg-[#101827] p-5"
              >
                <p className="text-sm text-slate-400">
                  {metric.label}
                </p>

                <h3 className="mt-3 text-xl font-semibold">
                  {metric.value}
                </h3>
              </div>

            ))}

          </section>

          <section className="rounded-xl border border-slate-800 bg-[#101827] p-5">

            <div className="mb-5 flex flex-wrap items-center justify-between gap-4">

              <div>
                <h2 className="font-semibold">
                  Price History
                </h2>

                <p className="mt-1 text-xs text-slate-500">
                  Daily candlesticks and trading volume
                </p>
              </div>

              <div className="flex flex-wrap gap-2">

                {periods.map((item) => (
                  <button
                    key={item.value}
                    onClick={() =>
                      setPeriod(item.value)
                    }
                    className={`rounded-lg px-3 py-2 text-xs ${
                      period === item.value
                        ? 'bg-blue-600 text-white'
                        : 'bg-slate-800 text-slate-400'
                    }`}
                  >
                    {item.label}
                  </button>
                ))}

              </div>

            </div>

            <CandlestickChart data={data.data} />

          </section>

          <section className="rounded-xl border border-slate-800 bg-[#101827] p-5">

            <h2 className="mb-5 font-semibold">
              Recent Trading Sessions
            </h2>

            <div className="overflow-x-auto">

              <table className="w-full text-left text-sm">

                <thead className="border-b border-slate-800 text-xs text-slate-500">
                  <tr>
                    {[
                      'Date',
                      'Open',
                      'High',
                      'Low',
                      'Close',
                      'Volume',
                    ].map((heading) => (
                      <th
                        key={heading}
                        className="px-3 py-3"
                      >
                        {heading}
                      </th>
                    ))}
                  </tr>
                </thead>

                <tbody>

                  {[...data.data]
                    .sort((a, b) =>
                      b.time.localeCompare(a.time)
                    )
                    .slice(0, 10)
                    .map((candle) => (

                    <tr
                      key={candle.time}
                      className="border-b border-slate-800/60"
                    >

                      <td className="px-3 py-3">
                        {candle.time}
                      </td>

                      <td className="px-3 py-3">
                        {candle.open.toFixed(2)}
                      </td>

                      <td className="px-3 py-3">
                        {candle.high.toFixed(2)}
                      </td>

                      <td className="px-3 py-3">
                        {candle.low.toFixed(2)}
                      </td>

                      <td className={`px-3 py-3 ${
                        candle.close >= candle.open
                          ? 'text-emerald-400'
                          : 'text-red-400'
                      }`}>
                        {candle.close.toFixed(2)}
                      </td>

                      <td className="px-3 py-3">
                        {candle.volume?.toLocaleString('en-IN') ?? 'N/A'}
                      </td>

                    </tr>

                  ))}

                </tbody>

              </table>

            </div>

          </section>

          <p className="text-xs text-slate-500">
            Source: {data.source}.
            Adjusted daily prices may be delayed.
            Not an exchange-grade real-time feed.
          </p>

        </>
      )}

    </div>
  )
}
