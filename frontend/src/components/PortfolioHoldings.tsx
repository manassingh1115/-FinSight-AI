
import {
  Pencil,
  Trash2,
  Plus
} from 'lucide-react'

import type {
  Currency,
  ValuedHolding
} from '../api/portfolio'

import {
  formatCurrency,
  formatPercent,
  formatQuantity,
  formatDate,
  getProfitColor
} from '../utils/portfolio'

interface Props {
  holdings: ValuedHolding[]
  currency: Currency
  pending: boolean
  onAdd: () => void
  onEdit: (holding: ValuedHolding) => void
  onRemove: (holding: ValuedHolding) => void
}

export default function PortfolioHoldings({
  holdings,
  currency,
  pending,
  onAdd,
  onEdit,
  onRemove
}: Props) {

  const headers = [
    'Stock',
    'Quantity',
    'Buy Price',
    'Current Price',
    'Investment',
    'Current Value',
    'Profit / Loss',
    'Return',
    'Allocation',
    'Actions'
  ]

  return (

    <section className="rounded-xl border border-slate-800 bg-slate-900">

      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 p-5">

        <div>

          <h2 className="text-lg font-semibold text-white">
            Portfolio Holdings
          </h2>

          <p className="mt-1 text-sm text-slate-400">
            {holdings.length} purchase lot(s)
          </p>

        </div>

        <button
          onClick={onAdd}
          disabled={pending}
          className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm text-white disabled:opacity-50"
        >
          <Plus size={16} />
          Add Holding
        </button>

      </div>

      {holdings.length === 0 ? (

        <div className="p-12 text-center">

          <p className="font-medium text-white">
            No holdings yet
          </p>

          <p className="mt-2 text-sm text-slate-400">
            Add your first stock to begin portfolio analysis.
          </p>

        </div>

      ) : (

        <div className="overflow-x-auto">

          <table className="w-full whitespace-nowrap text-left text-sm">

            <thead className="bg-slate-950 text-slate-400">

              <tr>

                {headers.map(header => (

                  <th
                    key={header}
                    className="px-4 py-4 font-medium"
                  >
                    {header}
                  </th>

                ))}

              </tr>

            </thead>

            <tbody className="divide-y divide-slate-800">

              {holdings.map(holding => (

                <tr
                  key={holding.id}
                  className="text-slate-300 hover:bg-slate-800/50"
                >

                  <td className="px-4 py-4">

                    <p className="font-semibold text-white">
                      {holding.symbol}
                    </p>

                    <p className="mt-1 text-xs text-slate-400">
                      Bought: {formatDate(holding.purchase_date)}
                    </p>

                    {holding.status === 'unavailable' && (
                      <p className="mt-1 text-xs text-amber-400">
                        Price unavailable
                      </p>
                    )}

                  </td>

                  <td className="px-4 py-4">
                    {formatQuantity(holding.quantity)}
                  </td>

                  <td className="px-4 py-4">
                    {formatCurrency(holding.purchase_price, currency)}
                  </td>

                  <td className="px-4 py-4">

                    {formatCurrency(holding.current_price, currency)}

                    <p className="mt-1 text-xs text-slate-500">
                      {formatDate(holding.price_date)}
                    </p>

                  </td>

                  <td className="px-4 py-4">
                    {formatCurrency(holding.invested_amount, currency)}
                  </td>

                  <td className="px-4 py-4">
                    {formatCurrency(holding.current_value, currency)}
                  </td>

                  <td className={`px-4 py-4 ${getProfitColor(holding.profit_loss)}`}>
                    {formatCurrency(holding.profit_loss, currency)}
                  </td>

                  <td className={`px-4 py-4 ${getProfitColor(holding.return_percent)}`}>
                    {formatPercent(holding.return_percent, true)}
                  </td>

                  <td className="px-4 py-4">
                    {formatPercent(holding.allocation_percent)}
                  </td>

                  <td className="px-4 py-4">

                    <div className="flex items-center gap-3">

                      <button
                        title="Edit holding"
                        aria-label={`Edit ${holding.symbol}`}
                        disabled={pending}
                        onClick={() => onEdit(holding)}
                        className="text-blue-400 hover:text-blue-300 disabled:opacity-50"
                      >
                        <Pencil size={16} />
                      </button>

                      <button
                        title="Remove holding"
                        aria-label={`Remove ${holding.symbol}`}
                        disabled={pending}
                        onClick={() => onRemove(holding)}
                        className="text-red-400 hover:text-red-300 disabled:opacity-50"
                      >
                        <Trash2 size={16} />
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
