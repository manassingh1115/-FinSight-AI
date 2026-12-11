
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer
} from 'recharts'

import type {
  PortfolioAnalytics,
  Currency
} from '../api/portfolio'

import {
  formatCurrency,
  formatPercent
} from '../utils/portfolio'


const COLORS = [
  '#3b82f6',
  '#8b5cf6',
  '#14b8a6',
  '#f59e0b',
  '#ec4899',
  '#06b6d4',
  '#84cc16',
  '#f97316',
  '#6366f1',
  '#64748b'
]


interface AllocationItem {
  name: string
  value: number
  allocation: number
}

interface ChartProps {
  title: string
  label: string
  data: AllocationItem[]
  currency: Currency
}

function AllocationChart({
  title,
  label,
  data,
  currency
}: ChartProps) {

  return (

    <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">

      <h2 className="text-lg font-semibold text-white">
        {title}
      </h2>

      <p className="mt-1 text-sm text-slate-400">
        Distribution by current market value
      </p>

      {data.length === 0 ? (

        <div className="flex h-64 items-center justify-center text-slate-400">
          No allocation data available
        </div>

      ) : (

        <>

          <div className="relative h-64">

            <ResponsiveContainer width="100%" height="100%">

              <PieChart>

                <Pie
                  data={data}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={65}
                  outerRadius={100}
                  paddingAngle={2}
                  stroke="none"
                >

                  {data.map((item, index) => (

                    <Cell
                      key={item.name}
                      fill={COLORS[index % COLORS.length]}
                    />

                  ))}

                </Pie>

                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    border: '1px solid #334155',
                    borderRadius: 8,
                    color: '#ffffff'
                  }}
                  itemStyle={{
                    color: '#ffffff'
                  }}
                  formatter={value =>
                    formatCurrency(Number(value), currency)
                  }
                />

              </PieChart>

            </ResponsiveContainer>

            <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">

              <span className="text-3xl font-bold text-white">
                {data.length}
              </span>

              <span className="text-xs text-slate-400">
                {label}
              </span>

            </div>

          </div>

          <div className="space-y-3">

            {data.map((item, index) => (

              <div key={item.name}>

                <div className="mb-1 flex items-center justify-between gap-2 text-sm">

                  <div className="flex items-center gap-2">

                    <span
                      className="h-3 w-3 shrink-0 rounded-sm"
                      style={{
                        backgroundColor:
                          COLORS[index % COLORS.length]
                      }}
                    />

                    <span className="text-slate-300">
                      {item.name}
                    </span>

                  </div>

                  <span className="font-medium text-white">
                    {formatPercent(item.allocation)}
                  </span>

                </div>

                <div className="h-2 overflow-hidden rounded-full bg-slate-800">

                  <div
                    className="h-full rounded-full"
                    style={{
                      width: `${item.allocation}%`,
                      backgroundColor:
                        COLORS[index % COLORS.length]
                    }}
                  />

                </div>

                <p className="mt-1 text-right text-xs text-slate-400">

                  {formatCurrency(item.value, currency)}

                </p>

              </div>

            ))}

          </div>

        </>

      )}

    </section>
  )
}


interface Props {
  analytics: PortfolioAnalytics
}


export default function PortfolioAllocation({
  analytics
}: Props) {

  const currency = analytics.summary.currency

  const stocks = analytics.stock_allocation.map(
    item => ({
      name: item.symbol,
      value: item.value,
      allocation: item.allocation_percent
    })
  )

  const sectors = analytics.sector_allocation.map(
    item => ({
      name: item.sector,
      value: item.value,
      allocation: item.allocation_percent
    })
  )

  return (

    <div className="space-y-3">

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">

        <AllocationChart
          title="Stock Allocation"
          label="Stocks"
          data={stocks}
          currency={currency}
        />

        <AllocationChart
          title="Sector Allocation"
          label="Sectors"
          data={sectors}
          currency={currency}
        />

      </div>

      <p className="text-xs text-slate-400">

        Allocation basis: {analytics.allocation_basis}

        {analytics.status === 'partial' &&
          ' — Some holdings are excluded because market prices are unavailable.'}

      </p>

    </div>
  )
}
