
import { useState } from 'react'
import { Plus, X, Search } from 'lucide-react'

interface Props {
  onClose: () => void
  onAdd: (symbol: string) => void
  pending: boolean
  error?: string
}

const popularStocks = [
  'RELIANCE.NS',
  'TCS.NS',
  'INFY.NS',
  'HDFCBANK.NS',
  'SBIN.NS',
  'ITC.NS',
  'TATAMOTORS.NS',
  'AAPL',
  'MSFT',
  'NVDA',
  'TSLA',
  'AMZN',
]

export default function AddStockModal({
  onClose,
  onAdd,
  pending,
  error,
}: Props) {

  const [symbol, setSymbol] = useState('')

  const normalized = symbol.trim().toUpperCase()

  const valid =
    /^[A-Z0-9.^=_-]{1,30}$/.test(normalized)

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">

      <section
        role="dialog"
        aria-modal="true"
        aria-label="Add stock"
        className="w-full max-w-lg rounded-2xl border border-slate-700 bg-[#101827] p-6 shadow-xl"
      >

        <div className="mb-6 flex items-center justify-between">

          <h2 className="text-xl font-semibold">
            Add Stock
          </h2>

          <button
            onClick={onClose}
            disabled={pending}
            aria-label="Close"
            className="text-slate-400 hover:text-white"
          >
            <X size={22} />
          </button>

        </div>

        <form
          onSubmit={(event) => {
            event.preventDefault()

            if (valid && !pending) {
              onAdd(normalized)
            }
          }}
        >

          <label className="mb-2 block text-sm text-slate-400">
            Stock Symbol
          </label>

          <div className="flex items-center gap-3 rounded-lg border border-slate-700 bg-[#080d17] px-4">

            <Search
              size={18}
              className="text-slate-500"
            />

            <input
              autoFocus
              value={symbol}
              maxLength={30}
              disabled={pending}
              onChange={(event) =>
                setSymbol(event.target.value.toUpperCase())
              }
              placeholder="Example: RELIANCE.NS"
              aria-label="Stock symbol"
              className="w-full bg-transparent py-3 outline-none"
            />

          </div>

          <p className="mt-2 text-xs text-slate-500">
            Use .NS for NSE stocks and .BO for BSE stocks.
          </p>

          <h3 className="mb-3 mt-6 text-sm text-slate-400">
            Popular Stocks
          </h3>

          <div className="flex flex-wrap gap-2">

            {popularStocks.map((stock) => (

              <button
                key={stock}
                type="button"
                disabled={pending}
                onClick={() => setSymbol(stock)}
                className={`rounded-lg border px-3 py-2 text-xs ${
                  symbol === stock
                    ? 'border-blue-500 bg-blue-500/10 text-blue-400'
                    : 'border-slate-700 text-slate-400 hover:bg-slate-800'
                }`}
              >
                {stock}
              </button>

            ))}

          </div>

          {error && (
            <p role="alert" className="mt-4 text-sm text-red-400">
              {error}
            </p>
          )}

          <div className="mt-6 flex justify-end gap-3">

            <button
              type="button"
              onClick={onClose}
              disabled={pending}
              className="rounded-lg border border-slate-700 px-4 py-2 text-sm"
            >
              Cancel
            </button>

            <button
              type="submit"
              disabled={!valid || pending}
              className="flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-2 text-sm hover:bg-blue-500 disabled:opacity-50"
            >
              <Plus size={17} />

              {pending ? 'Adding...' : 'Add Stock'}

            </button>

          </div>

        </form>

      </section>

    </div>
  )
}
