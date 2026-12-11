
import { Link } from 'react-router-dom'

import {
  Trash2,
  ChartCandlestick,
  Bookmark,
} from 'lucide-react'

export interface WatchlistStock {
  symbol: string
  name?: string
  price?: number
  changePercent?: number
  currency?: string
}

interface Props {
  stocks: WatchlistStock[]
  onRemove: (symbol: string) => void
  disabled?: boolean
}

function formatPrice(
  value?: number,
  currency?: string
) {
  if (
    typeof value !== 'number' ||
    !Number.isFinite(value)
  ) {
    return 'N/A'
  }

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

export default function WatchlistTable({
  stocks,
  onRemove,
  disabled = false,
}: Props) {

  return (
    <section className="rounded-xl border border-slate-800 bg-[#101827] p-5">

      <h2 className="mb-5 text-lg font-semibold">
        Tracked Stocks
      </h2>

      {stocks.length === 0 ? (

        <div className="flex flex-col items-center py-14">

          <Bookmark
            size={42}
            className="mb-4 text-slate-600"
          />

          <h3 className="font-medium">
            No stocks available
          </h3>

          <p className="mt-2 text-sm text-slate-400">
            Add stocks to begin tracking them.
          </p>

        </div>

      ) : (

        <div className="overflow-x-auto">

          <table className="w-full text-left text-sm">

            <thead className="border-b border-slate-800 text-xs text-slate-400">

              <tr>
                <th className="p-3">Symbol</th>
                <th className="p-3">Company</th>
                <th className="p-3">Price</th>
                <th className="p-3">Change %</th>
                <th className="p-3">Actions</th>
              </tr>

            </thead>

            <tbody>

              {stocks.map((stock) => (

                <tr
                  key={stock.symbol}
                  className="border-b border-slate-800/60 hover:bg-slate-800/30"
                >

                  <td className="whitespace-nowrap p-3 font-semibold">
                    {stock.symbol}
                  </td>

                  <td className="p-3 text-slate-400">
                    {stock.name || '—'}
                  </td>

                  <td className="whitespace-nowrap p-3">
                    {formatPrice(
                      stock.price,
                      stock.currency
                    )}
                  </td>

                  <td className={`p-3 ${
                    stock.changePercent === undefined
                      ? 'text-slate-400'
                      : stock.changePercent > 0
                        ? 'text-emerald-400'
                        : stock.changePercent < 0
                          ? 'text-red-400'
                          : 'text-slate-400'
                  }`}>

                    {stock.changePercent === undefined
                      ? 'N/A'
                      : `${stock.changePercent > 0 ? '+' : ''}${stock.changePercent.toFixed(2)}%`}

                  </td>

                  <td className="p-3">

                    <div className="flex items-center gap-3">

                      <Link
                        to={`/markets?symbol=${encodeURIComponent(stock.symbol)}`}
                        title="Open Market Explorer"
                        className="rounded-lg bg-blue-500/10 p-2 text-blue-400 hover:bg-blue-500/20"
                      >
                        <ChartCandlestick size={17} />
                      </Link>

                      <button
                        disabled={disabled}
                        onClick={() => onRemove(stock.symbol)}
                        title="Remove stock"
                        aria-label={`Remove ${stock.symbol}`}
                        className="rounded-lg bg-red-500/10 p-2 text-red-400 hover:bg-red-500/20 disabled:opacity-50"
                      >
                        <Trash2 size={17} />
                      </button>

                    </div>

                  </td>

                </tr>

              ))}

            </tbody>

          </table>

        </div>

      )}

    </section>
  )
}
