
import { useState } from 'react'

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts'

import {
  formatLabel,
  formatValue,
} from '../utils/analysis'

type Report = Record<string, unknown>

interface ModelResult {
  model_name: string
  rank?: number
  samples?: number
  metrics: Record<string, unknown>
  confusion_matrix?: unknown
}

interface ModelPerformanceProps {
  data: unknown
}

function asRecord(value: unknown): Report {
  if (
    value !== null &&
    typeof value === 'object' &&
    !Array.isArray(value)
  ) {
    return value as Report
  }

  return {}
}

function getModels(value: unknown): ModelResult[] {
  if (!Array.isArray(value)) return []

  return value
    .filter((item) =>
      typeof item?.model_name === 'string'
    )
    .map((item) => ({
      model_name: item.model_name,
      rank: item.rank,
      samples: item.samples,
      metrics: asRecord(item.metrics),
      confusion_matrix: item.confusion_matrix,
    }))
}

export default function ModelPerformance({
  data,
}: ModelPerformanceProps) {

  const [task, setTask] =
    useState<'regression' | 'classification'>(
      'classification'
    )

  const [selectedMetric, setSelectedMetric] =
    useState('')

  const report = asRecord(data)

  const leaderboard = asRecord(
    report.validation_leaderboard
  )

  const selectedModels = asRecord(
    report.selected_models
  )

  const models = getModels(leaderboard[task])

  const metricNames = Array.from(
    new Set(
      models.flatMap((model) =>
        Object.keys(model.metrics).filter(
          (key) =>
            typeof model.metrics[key] === 'number' &&
            Number.isFinite(model.metrics[key])
        )
      )
    )
  )

  const preferredMetric =
    task === 'classification'
      ? 'accuracy'
      : 'rmse'

  const metric = metricNames.includes(selectedMetric)
    ? selectedMetric
    : metricNames.includes(preferredMetric)
      ? preferredMetric
      : metricNames[0]

  const chartData = models
    .filter((model) =>
      typeof model.metrics[metric] === 'number' &&
      Number.isFinite(model.metrics[metric])
    )
    .map((model) => ({
      model: formatLabel(model.model_name),
      value: Number(model.metrics[metric]),
    }))

  const winner = selectedModels[task]

  const winningModel = models.find(
    (model) => model.model_name === winner
  )

  const matrix = winningModel?.confusion_matrix

  const validMatrix =
    Array.isArray(matrix) &&
    matrix.length === 2 &&
    matrix.every(
      (row) =>
        Array.isArray(row) &&
        row.length === 2 &&
        row.every(
          (value) =>
            typeof value === 'number' &&
            Number.isFinite(value)
        )
    )

  return (
    <div className="space-y-6">

      <section className="grid gap-4 md:grid-cols-3">

        {[
          {
            label: 'Validation Samples',
            value: report.validation_samples,
          },
          {
            label: 'Test Samples',
            value: report.test_samples,
          },
          {
            label: 'Engineered Features',
            value: report.feature_count,
          },
        ].map((item) => (
          <div
            key={item.label}
            className="rounded-xl border border-slate-800 bg-[#101827] p-5"
          >
            <p className="text-sm text-slate-400">
              {item.label}
            </p>

            <h3 className="mt-3 text-2xl font-bold">
              {formatValue(item.value)}
            </h3>
          </div>
        ))}

      </section>

      <section className="rounded-xl border border-slate-800 bg-[#101827] p-5">

        <div className="flex flex-wrap items-center justify-between gap-4">

          <h2 className="text-lg font-semibold">
            Model Comparison
          </h2>

          <div className="flex gap-2">

            {(['classification', 'regression'] as const)
              .map((item) => (

                <button
                  key={item}
                  onClick={() => {
                    setTask(item)
                    setSelectedMetric('')
                  }}
                  className={`rounded-lg px-4 py-2 text-sm ${
                    task === item
                      ? 'bg-blue-600 text-white'
                      : 'bg-slate-800 text-slate-400'
                  }`}
                >
                  {formatLabel(item)}
                </button>

              ))}

          </div>

        </div>

        <div className="mt-5 rounded-lg border border-emerald-500/20 bg-emerald-500/5 p-4">

          <p className="text-xs text-emerald-400">
            VALIDATION-SELECTED MODEL
          </p>

          <h3 className="mt-2 text-xl font-semibold">
            {typeof winner === 'string'
              ? formatLabel(winner)
              : 'Not available'}
          </h3>

        </div>

        {metricNames.length > 0 && (

          <div className="mt-6">

            <select
              value={metric}
              onChange={(event) =>
                setSelectedMetric(event.target.value)
              }
              aria-label="Performance metric"
              className="mb-5 rounded-lg border border-slate-700 bg-[#080d17] px-4 py-2 text-sm"
            >

              {metricNames.map((name) => (
                <option key={name} value={name}>
                  {formatLabel(name)}
                </option>
              ))}

            </select>

            <ResponsiveContainer
              width="100%"
              height={350}
            >

              <BarChart
                data={chartData}
                layout="vertical"
                margin={{ left: 20, right: 25 }}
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
                  dataKey="model"
                  width={150}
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
                  dataKey="value"
                  name={formatLabel(metric)}
                  fill="#3b82f6"
                  radius={[0, 5, 5, 0]}
                  isAnimationActive={false}
                />

              </BarChart>

            </ResponsiveContainer>

          </div>

        )}

        {models.length === 0 && (
          <p className="mt-5 text-sm text-slate-400">
            No model leaderboard is available.
          </p>
        )}

      </section>

      <section className="rounded-xl border border-slate-800 bg-[#101827] p-5">

        <h2 className="mb-5 text-lg font-semibold">
          Validation Leaderboard
        </h2>

        <div className="overflow-x-auto">

          <table className="w-full text-left text-sm">

            <thead className="border-b border-slate-800 text-xs text-slate-400">

              <tr>
                <th className="p-3">Rank</th>
                <th className="p-3">Model</th>

                {metricNames.map((name) => (
                  <th
                    key={name}
                    className="whitespace-nowrap p-3"
                  >
                    {formatLabel(name)}
                  </th>
                ))}

              </tr>

            </thead>

            <tbody>

              {models.map((model, index) => (

                <tr
                  key={model.model_name}
                  className={`border-b border-slate-800 ${
                    model.model_name === winner
                      ? 'bg-emerald-500/5'
                      : ''
                  }`}
                >

                  <td className="p-3">
                    {model.rank ?? index + 1}
                  </td>

                  <td className="whitespace-nowrap p-3 font-medium">
                    {formatLabel(model.model_name)}
                  </td>

                  {metricNames.map((name) => (
                    <td
                      key={name}
                      className="p-3 text-slate-300"
                    >
                      {formatValue(model.metrics[name])}
                    </td>
                  ))}

                </tr>

              ))}

            </tbody>

          </table>

        </div>

      </section>

      {task === 'classification' && validMatrix && (

        <section className="rounded-xl border border-slate-800 bg-[#101827] p-5">

          <h2 className="text-lg font-semibold">
            Validation Confusion Matrix
          </h2>

          <p className="mt-2 text-xs text-slate-400">
            Selected classification model
          </p>

          <div className="mx-auto mt-6 max-w-md">

            <div className="mb-3 text-center text-sm text-slate-400">
              Predicted Class
            </div>

            <div className="grid grid-cols-3 gap-2 text-center">

              <div />

              <div className="p-2 text-xs text-slate-400">
                Non-Upward
              </div>

              <div className="p-2 text-xs text-slate-400">
                Upward
              </div>

              {matrix.map((row, i) => (

                <div
                  key={i}
                  className="contents"
                >

                  <div className="flex items-center justify-center text-xs text-slate-400">
                    Actual {i === 0
                      ? 'Non-Upward'
                      : 'Upward'}
                  </div>

                  {row.map((value: number, j: number) => (

                    <div
                      key={j}
                      className={`rounded-lg p-6 text-xl font-bold ${
                        i === j
                          ? 'bg-emerald-500/20 text-emerald-400'
                          : 'bg-red-500/15 text-red-400'
                      }`}
                    >
                      {value}
                    </div>

                  ))}

                </div>

              ))}

            </div>

          </div>

        </section>

      )}

      <p className="text-xs text-slate-500">
        Models are compared using validation results.
        Historical model performance does not guarantee
        future prediction accuracy.
      </p>

    </div>
  )
}
