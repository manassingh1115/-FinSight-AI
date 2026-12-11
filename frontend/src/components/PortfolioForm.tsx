
import { useState } from 'react'
import type { FormEvent } from 'react'
import { X } from 'lucide-react'

import type {
  Portfolio,
  PortfolioCreate,
  Currency
} from '../api/portfolio'

interface Props {
  portfolio?: Portfolio
  pending: boolean
  error?: string
  onClose: () => void
  onSubmit: (payload: PortfolioCreate) => void
}

export default function PortfolioForm({
  portfolio,
  pending,
  error,
  onClose,
  onSubmit
}: Props) {

  const [name, setName] = useState(
    portfolio?.name ?? ''
  )

  const [description, setDescription] = useState(
    portfolio?.description ?? ''
  )

  const [currency, setCurrency] = useState<Currency>(
    portfolio?.currency ?? 'INR'
  )

  const inputClass =
    'w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-white outline-none focus:border-blue-500'

  function handleSubmit(event: FormEvent) {

    event.preventDefault()

    onSubmit({
      name: name.trim(),
      description: description.trim() || null,
      currency
    })
  }

  return (

    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">

      <div
        role="dialog"
        aria-modal="true"
        aria-label="Portfolio details"
        className="w-full max-w-lg rounded-2xl border border-slate-700 bg-slate-900 p-6"
      >

        <div className="mb-6 flex items-center justify-between">

          <h2 className="text-xl font-bold text-white">
            {portfolio
              ? 'Edit Portfolio'
              : 'Create Portfolio'}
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
              Portfolio Name
            </span>

            <input
              className={inputClass}
              value={name}
              onChange={event =>
                setName(event.target.value)
              }
              placeholder="Indian Growth Portfolio"
              required
              maxLength={100}
            />

          </label>

          <label className="block space-y-2">

            <span className="text-sm text-slate-300">
              Description
            </span>

            <textarea
              className={inputClass}
              value={description}
              onChange={event =>
                setDescription(event.target.value)
              }
              rows={3}
              maxLength={1000}
            />

          </label>

          <label className="block space-y-2">

            <span className="text-sm text-slate-300">
              Portfolio Currency
            </span>

            <select
              className={inputClass}
              value={currency}
              disabled={(portfolio?.holding_count ?? 0) > 0}
              onChange={event =>
                setCurrency(event.target.value as Currency)
              }
            >
              <option value="INR">
                INR - Indian Rupee
              </option>

              <option value="USD">
                USD - US Dollar
              </option>
            </select>

          </label>

          <p className="text-xs text-slate-400">
            All holdings must use the selected currency.
          </p>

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
              className="rounded-lg bg-blue-600 px-4 py-2 font-medium text-white disabled:opacity-50"
            >
              {pending
                ? 'Saving...'
                : portfolio
                  ? 'Save Changes'
                  : 'Create Portfolio'}
            </button>

          </div>

        </form>

      </div>

    </div>
  )
}
