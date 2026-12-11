
import {
  Wallet,
  TrendingUp,
  TrendingDown,
  PieChart,
  Briefcase,
  AlertTriangle
} from 'lucide-react'

import type {
  PortfolioAnalytics
} from '../api/portfolio'

import {
  formatCurrency,
  formatPercent,
  getProfitColor
} from '../utils/portfolio'

interface Props {
  analytics: PortfolioAnalytics
}

export default function PortfolioSummary({
  analytics
}: Props) {

  const summary = analytics.summary

  const currency = summary.currency

  const positive = (
    summary.total_profit_loss ?? 0
  ) >= 0

  const cards = [
    {
      title: 'Total Investment',
      value: formatCurrency(
        summary.total_invested,
        currency
      ),
      icon: Wallet,
      color: 'text-blue-400',
      valueColor: 'text-white'
    },
    {
      title: 'Current Market Value',
      value: formatCurrency(
        summary.current_value,
        currency
      ),
      icon: Briefcase,
      color: 'text-purple-400',
      valueColor: 'text-white'
    },
    {
      title: 'Unrealized Profit / Loss',
      value: formatCurrency(
        summary.total_profit_loss,
        currency
      ),
      icon: positive
        ? TrendingUp
        : TrendingDown,
      color: getProfitColor(
        summary.total_profit_loss
      ),
      valueColor: getProfitColor(
        summary.total_profit_loss
      )
    },
    {
      title: 'Portfolio Return',
      value: formatPercent(
        summary.return_percent,
        true
      ),
      icon: PieChart,
      color: getProfitColor(
        summary.return_percent
      ),
      valueColor: getProfitColor(
        summary.return_percent
      )
    }
  ]

  return (
    <div className="space-y-4">

      {analytics.status === 'partial' && (
        <div className="flex gap-3 rounded-xl border border-amber-500/30 bg-amber-500/10 p-4">

          <AlertTriangle
            className="shrink-0 text-amber-400"
            size={20}
          />

          <div>
            <p className="font-semibold text-amber-400">
              Partial portfolio valuation
            </p>

            <p className="mt-1 text-sm text-slate-300">
              Market prices are unavailable for{' '}
              {summary.unavailable_holdings}{' '}
              holding(s). Complete portfolio returns
              cannot be calculated.
            </p>

            <p className="mt-2 text-sm text-slate-300">
              Available holdings value:{' '}
              {formatCurrency(
                summary.valued_current_value,
                currency
              )}
            </p>
          </div>

        </div>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

        {cards.map((card) => {

          const Icon = card.icon

          return (
            <div
              key={card.title}
              className="rounded-xl border border-slate-800 bg-slate-900 p-5"
            >

              <div className="mb-4 flex items-center justify-between">

                <span className="text-sm text-slate-400">
                  {card.title}
                </span>

                <Icon
                  size={20}
                  className={card.color}
                />

              </div>

              <p className={`break-words text-2xl font-bold ${card.valueColor}`}>
                {card.value}
              </p>

            </div>
          )
        })}

      </div>

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">

        {[
          {
            label: 'Total Holdings',
            value: summary.total_holdings,
            color: 'text-white'
          },
          {
            label: 'Profitable Holdings',
            value: summary.profitable_holdings,
            color: 'text-emerald-400'
          },
          {
            label: 'Loss-making Holdings',
            value: summary.loss_making_holdings,
            color: 'text-red-400'
          },
          {
            label: 'Valued Holdings',
            value: summary.valued_holdings,
            color: 'text-blue-400'
          }
        ].map((item) => (

          <div
            key={item.label}
            className="rounded-xl border border-slate-800 bg-slate-900 p-4"
          >

            <p className="text-xs text-slate-400">
              {item.label}
            </p>

            <p className={`mt-2 text-xl font-semibold ${item.color}`}>
              {item.value}
            </p>

          </div>

        ))}

      </div>

    </div>
  )
}
