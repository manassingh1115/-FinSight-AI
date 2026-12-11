
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts'

import { formatLabel } from '../utils/analysis'

export interface ShapFeature {
  feature: string
  mean_absolute_shap: number
  mean_signed_shap: number
  importance_percent: number
  rank: number
}

interface Props {
  data: ShapFeature[]
}

export default function ShapFeatureImportance({
  data,
}: Props) {

  const chartData = [...data]
    .filter((item) =>
      Number.isFinite(item.mean_absolute_shap)
    )
    .sort(
      (a, b) =>
        b.mean_absolute_shap - a.mean_absolute_shap
    )
    .slice(0, 15)
    .map((item) => ({
      feature: formatLabel(item.feature),
      importance: item.mean_absolute_shap,
    }))

  return (
    <section className="rounded-xl border border-slate-800 bg-[#101827] p-5">

      <h2 className="text-lg font-semibold">
        Global Feature Importance
      </h2>

      <p className="mb-6 mt-2 text-sm text-slate-400">
        Top 15 features ranked by mean absolute SHAP value.
      </p>

      {chartData.length === 0 ? (

        <p className="text-sm text-slate-400">
          No feature importance data available.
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
              itemStyle={{ color: '#60a5fa' }}
            />

            <Bar
              dataKey="importance"
              name="Mean Absolute SHAP"
              fill="#3b82f6"
              radius={[0, 5, 5, 0]}
              isAnimationActive={false}
            />

          </BarChart>

        </ResponsiveContainer>

      )}

      <p className="mt-4 text-xs text-slate-500">
        Higher values indicate greater average influence
        on the model output, not causation.
      </p>

    </section>
  )
}
