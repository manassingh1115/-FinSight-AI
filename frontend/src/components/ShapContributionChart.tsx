
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceLine,
} from 'recharts'

import type {
  ShapFeature,
} from './ShapFeatureImportance'

import { formatLabel } from '../utils/analysis'

interface Props {
  data: ShapFeature[]
}

export default function ShapContributionChart({
  data,
}: Props) {

  const chartData = [...data]
    .filter((item) =>
      Number.isFinite(item.mean_signed_shap)
    )
    .sort(
      (a, b) =>
        Math.abs(b.mean_signed_shap) -
        Math.abs(a.mean_signed_shap)
    )
    .slice(0, 15)
    .map((item) => ({
      feature: formatLabel(item.feature),
      contribution: item.mean_signed_shap,
    }))

  return (
    <section className="rounded-xl border border-slate-800 bg-[#101827] p-5">

      <h2 className="text-lg font-semibold">
        Signed Feature Contributions
      </h2>

      <p className="mb-6 mt-2 text-sm text-slate-400">
        Average positive and negative contributions
        across explained observations.
      </p>

      {chartData.length === 0 ? (

        <p className="text-sm text-slate-400">
          No contribution data available.
        </p>

      ) : (

        <ResponsiveContainer
          width="100%"
          height={Math.max(300, chartData.length * 34)}
        >

          <BarChart
            data={chartData}
            layout="vertical"
            margin={{ left: 15, right: 25 }}
          >

            <CartesianGrid
              stroke="#263244"
              strokeDasharray="3 3"
            />

            <XAxis
              type="number"
              stroke="#94a3b8"
              tick={{ fontSize: 11 }}
            />

            <YAxis
              type="category"
              dataKey="feature"
              width={170}
              stroke="#94a3b8"
              tick={{ fontSize: 11 }}
            />

            <Tooltip
              contentStyle={{
                background: '#101827',
                border: '1px solid #334155',
                borderRadius: '10px',
              }}
              labelStyle={{ color: '#e2e8f0' }}
            />

            <ReferenceLine
              x={0}
              stroke="#94a3b8"
            />

            <Bar
              dataKey="contribution"
              name="Mean Signed SHAP"
              isAnimationActive={false}
            >

              {chartData.map((item) => (

                <Cell
                  key={item.feature}
                  fill={
                    item.contribution >= 0
                      ? '#22c55e'
                      : '#ef4444'
                  }
                />

              ))}

            </Bar>

          </BarChart>

        </ResponsiveContainer>

      )}

      <div className="mt-4 flex flex-wrap justify-center gap-6 text-xs">

        <span className="text-emerald-400">
          ● Positive model contribution
        </span>

        <span className="text-red-400">
          ● Negative model contribution
        </span>

      </div>

      <p className="mt-4 text-xs text-slate-500">
        Contributions are expressed in the model's
        explanation output units. Positive and negative
        values may cancel when averaged.
      </p>

    </section>
  )
}
