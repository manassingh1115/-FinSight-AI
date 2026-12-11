
import { useState } from 'react'
import type { FormEvent } from 'react'
import { X } from 'lucide-react'

import type {
  Holding,
  HoldingCreate,
  Currency
} from '../api/portfolio'

import {
  getTodayDate,
  formatCurrency
} from '../utils/portfolio'

interface Props {
  currency: Currency
  holding?: Holding
  pending: boolean
  error?: string
  onClose: () => void
  onSubmit: (payload: HoldingCreate) => void
}

export default function HoldingForm({
  currency,
  holding,
  pending,
  error,
  onClose,
  onSubmit
}: Props) {

  const [symbol, setSymbol] = useState(
    holding?.symbol ?? ''
  )

  const [quantity, setQuantity] = useState(
    String(holding?.quantity ?? '')
  )

  const [price, setPrice] = useState(
    String(holding?.purchase_price ?? '')
  )

  const [purchaseDate, setPurchaseDate] = useState(
    holding?.purchase_date ?? getTodayDate()
  )

  const investedAmount =
    Number(quantity) * Number(price)

  const inputClass =
    'w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-white outline-none focus:border-blue-500'

  function handleSubmit(event: FormEvent) {

    event.preventDefault()

    onSubmit({
      symbol: symbol.trim().toUpperCase(),
      quantity: Number(quantity),
      purchase_price: Number(price),
      purchase_date: purchaseDate
    })
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">

      <div
        role="dialog"
        aria-modal="true"
        aria-label="Stock holding"
        className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-slate-700 bg-slate-900 p-6"
      >

        <div className="mb-6 flex items-center justify-between">

          <h2 className="text-xl font-bold text-white">
            {holding ? 'Edit Holding' : 'Add Holding'}
          </h2>

          <button
            type="button"
            aria-label="Close"
            onClick={onClose}
            disabled={pending}
            className="text-slate-400 hover:text-white"
          >
            <X size={22} />
          </button>

        </div>

        <form
          onSubmit={handleSubmit}
          className="space-y-4"
        >

          <label className="block space-y-2">

            <span className="text-sm text-slate-300">
              Stock Symbol
            </span>

            <input
              className={inputClass}
              value={symbol}
              onChange={event =>
                setSymbol(event.target.value)
              }
              placeholder="RELIANCE.NS"
              required
              maxLength={30}
            />

          </label>

          <div className="flex flex-wrap gap-2">

            {(currency === 'INR'
              ? ['RELIANCE.NS', 'TCS.NS', 'INFY.NS', 'HDFCBANK.NS']
              : ['AAPL', 'MSFT', 'NVDA', 'GOOGL']
            ).map(item => (

              <button
                key={item}
                type="button"
                onClick={() => setSymbol(item)}
                className="rounded-md bg-slate-800 px-2 py-1 text-xs text-slate-300 hover:bg-blue-600"
              >
                {item}
              </button>

            ))}

          </div>

          <label className="block space-y-2">

            <span className="text-sm text-slate-300">
              Quantity
            </span>

            <input
              type="number"
              min="0.000001"
              step="0.000001"
              value={quantity}
              onChange={event =>
                setQuantity(event.target.value)
              }
              className={inputClass}
              required
            />

          </label>

          <label className="block space-y-2">

            <span className="text-sm text-slate-300">
              Purchase Price ({currency})
            </span>

            <input
              type="number"
              min="0.000001"
              step="0.000001"
              value={price}
              onChange={event =>
                setPrice(event.target.value)
              }
              className={inputClass}
              required
            />

          </label>

          <label className="block space-y-2">

            <span className="text-sm text-slate-300">
              Purchase Date
            </span>

            <input
              type="date"
              value={purchaseDate}
              max={getTodayDate()}
              onChange={event =>
                setPurchaseDate(event.target.value)
              }
              className={inputClass}
              required
            />

          </label>

          <div className="rounded-lg bg-slate-800 p-4">

            <p className="text-sm text-slate-400">
              Total Investment
            </p>

            <p className="mt-1 text-xl font-bold text-white">
              {formatCurrency(investedAmount, currency)}
            </p>

          </div>

          {error && (
            <p role="alert" className="text-sm text-red-400">
              {error}
            </p>
          )}

          <div className="flex justify-end gap-3">

            <button
              type="button"
              onClick={onClose}
              disabled={pending}
              className="rounded-lg bg-slate-800 px-4 py-2 text-white"
            >
              Cancel
            </button>

            <button
              type="submit"
              disabled={pending}
              className="rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-500 disabled:opacity-50"
            >
              {pending
                ? 'Saving...'
                : holding
                  ? 'Save Changes'
                  : 'Add Holding'}
            </button>

          </div>

        </form>

      </div>

    </div>
  )
}
