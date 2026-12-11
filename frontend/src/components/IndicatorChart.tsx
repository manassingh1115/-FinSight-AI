
import { useState } from 'react'

import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceLine,
} from 'recharts'

import type {
  IndicatorRecord,
} from '../api/analysis'

import { formatLabel } from '../utils/analysis'

interface IndicatorChartProps {
  data: IndicatorRecord[]
}

export default function IndicatorChart({
  data,
}: IndicatorChartProps) {

  const [selected, setSelected] = useState('rsi_14')

  const columns = Array.from(
    new Set(
      data.flatMap((record) =>
        Object.keys(record).filter(
          (key) => typeof record[key] === 'number'
        )
      )
    )
  ).filter(
    (key) => !['open', 'high', 'low', 'volume'].includes(key)
  )

  const indicator = columns.includes(selected)
    ? selected
    : columns[0]

  const chartData = [...data].sort(
    (a, b) => a.date.localeCompare(b.date)
  )

  if (!indicator || data.length === 0) {

    return (
      <div className="rounded-xl border border-slate-800 bg-[#101827] p-6 text-sm text-slate-400">
        No historical indicator data available.
      </div>
    )

  }

  const isRsi = /^rsi(?:_|$)/i.test(indicator)

  return (
    <section className="rounded-xl border border-slate-800 bg-[#101827] p-5">

      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">

        <div>

          <h2 className="font-semibold">
            Historical Indicators
          </h2>

          <p className="mt-1 text-xs text-slate-500">
            {data.length} historical observations
          </p>

        </div>

        <select
          value={indicator}
          onChange={(event) =>
            setSelected(event.target.value)
          }
          aria-label="Select technical indicator"
          className="rounded-lg border border-slate-700 bg-[#080d17] px-4 py-2 text-sm"
        >

          {columns.map((column) => (

            <option key={column} value={column}>
              {formatLabel(column)}
            </option>

          ))}

        </select>

      </div>

      <ResponsiveContainer width="100%" height={320}>

        <LineChart data={chartData}>

          <CartesianGrid
            stroke="#263244"
            strokeDasharray="3 3"
          />

          <XAxis
            dataKey="date"
            stroke="#64748b"
            tick={{ fontSize: 11 }}
            minTickGap={35}
          />

          <YAxis
            stroke="#64748b"
            tick={{ fontSize: 11 }}
            domain={isRsi ? [0, 100] : ['auto', 'auto']}
          />

          <Tooltip
            contentStyle={{
              background: '#0c1320',
              border: '1px solid #334155',
              borderRadius: '10px',
              color: '#e2e8f0',
            }}
          />

          {isRsi && (
            <>
              <ReferenceLine
                y={70}
                stroke="#ef4444"
                strokeDasharray="5 5"
              />

              <ReferenceLine
                y={30}
                stroke="#22c55e"
                strokeDasharray="5 5"
              />
            </>
          )}

          <Line
            type="monotone"
            dataKey={indicator}
            name={formatLabel(indicator)}
            stroke="#60a5fa"
            strokeWidth={2}
            dot={false}
            connectNulls={false}
            isAnimationActive={false}
          />

        </LineChart>

      </ResponsiveContainer>

    </section>
  )
}
