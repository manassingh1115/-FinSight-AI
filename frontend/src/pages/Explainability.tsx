
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'

import {
  BrainCircuit,
  RefreshCw,
  Layers,
  Database,
  Activity,
  BarChart3,
} from 'lucide-react'

import { predictionApi } from '../api/predictions'
import type { Horizon } from '../api/predictions'

import { getApiError } from '../api/client'

import {
  formatLabel,
  formatValue,
} from '../utils/analysis'

import LoadingState from '../components/LoadingState'
import ErrorState from '../components/ErrorState'
import SignalTable from '../components/SignalTable'

import ShapFeatureImportance from '../components/ShapFeatureImportance'
import ShapContributionChart from '../components/ShapContributionChart'

import type {
  ShapFeature,
} from '../components/ShapFeatureImportance'

type Task = 'classification' | 'regression'

type Report = Record<string, unknown>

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

function getFeatures(value: unknown): ShapFeature[] {

  if (!Array.isArray(value)) return []

  return value
    .map(asRecord)
    .filter((item) =>
      typeof item.feature === 'string' &&
      typeof item.mean_absolute_shap === 'number' &&
      Number.isFinite(item.mean_absolute_shap) &&
      typeof item.mean_signed_shap === 'number' &&
      Number.isFinite(item.mean_signed_shap)
    )
    .map((item, index) => ({
      feature: String(item.feature),
      mean_absolute_shap: Number(
        item.mean_absolute_shap
      ),
      mean_signed_shap: Number(
        item.mean_signed_shap
      ),
      importance_percent:
        typeof item.importance_percent === 'number'
          ? item.importance_percent
          : 0,
      rank:
        typeof item.rank === 'number'
          ? item.rank
          : index + 1,
    }))
    .sort((a, b) => a.rank - b.rank)
}

export default function Explainability() {

  const [horizon, setHorizon] =
    useState<Horizon>(5)

  const [task, setTask] =
    useState<Task>('classification')

  const [sampleIndex, setSampleIndex] =
    useState(0)

  const [search, setSearch] =
    useState('')

  const explanation = useQuery({

    queryKey: [
      'shap-explanation',
      horizon,
      task,
    ],

    queryFn: () =>
      predictionApi.getExplanation(
        horizon,
        task
      ),

    staleTime: 300000,
    retry: false,

  })

  const report = asRecord(explanation.data)

  const features = getFeatures(
    report.global_feature_importance
  )

  const samples = Array.isArray(
    report.individual_explanations
  )
    ? report.individual_explanations.map(asRecord)
    : []

  const selectedSample =
    samples[sampleIndex] ?? samples[0]

  const filteredFeatures = features.filter(
    (item) =>
      formatLabel(item.feature)
        .toLowerCase()
        .includes(search.toLowerCase()) ||
      item.feature
        .toLowerCase()
        .includes(search.toLowerCase())
  )

  return (
    <div className="space-y-6">

      <section className="flex flex-wrap items-center justify-between gap-4">

        <div>

          <div className="mb-2 flex items-center gap-2 text-sm text-blue-400">

            <BrainCircuit size={20} />

            EXPLAINABLE AI

          </div>

          <h1 className="text-3xl font-bold">
            SHAP Explainability
          </h1>

          <p className="mt-2 text-sm text-slate-400">
            Understand the financial indicators
            influencing machine learning outputs.
          </p>

        </div>

        <button
          onClick={() => void explanation.refetch()}
          disabled={explanation.isFetching}
          className="flex items-center gap-2 rounded-lg border border-slate-700 px-4 py-2 text-sm disabled:opacity-50"
        >

          <RefreshCw
            size={17}
            className={
              explanation.isFetching
                ? 'animate-spin'
                : ''
            }
          />

          Refresh

        </button>

      </section>

      <section className="rounded-xl border border-slate-800 bg-[#101827] p-5">

        <div className="flex flex-wrap items-center justify-between gap-4">

          <div>

            <p className="mb-3 text-sm text-slate-400">
              Prediction Horizon
            </p>

            <div className="flex gap-2">

              {([1, 5, 10] as Horizon[]).map((day) => (

                <button
                  key={day}
                  onClick={() => {
                    setHorizon(day)
                    setSampleIndex(0)
                  }}
                  className={`rounded-lg px-5 py-2 text-sm ${
                    horizon === day
                      ? 'bg-blue-600 text-white'
                      : 'bg-slate-800 text-slate-400'
                  }`}
                >
                  {day}D
                </button>

              ))}

            </div>

          </div>

          <div>

            <p className="mb-3 text-sm text-slate-400">
              Model Task
            </p>

            <div className="flex gap-2">

              {(['classification', 'regression'] as const)
                .map((item) => (

                  <button
                    key={item}
                    onClick={() => {
                      setTask(item)
                      setSampleIndex(0)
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

        </div>

      </section>

      {explanation.isLoading && (

        <LoadingState
          message="Loading SHAP explanations..."
        />

      )}

      {explanation.isError && (

        <ErrorState
          message={getApiError(explanation.error)}
          onRetry={() => void explanation.refetch()}
        />

      )}

      {explanation.data && !explanation.isError && (

        <>

          <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">

            {[
              {
                label: 'Explained Model',
                value: formatLabel(
                  formatValue(report.model)
                ),
                icon: BrainCircuit,
              },
              {
                label: 'Model Features',
                value: report.feature_count,
                icon: Layers,
              },
              {
                label: 'Explained Samples',
                value: report.explained_samples,
                icon: Activity,
              },
              {
                label: 'Background Samples',
                value: report.background_samples,
                icon: Database,
              },
            ].map((item) => (

              <div
                key={item.label}
                className="rounded-xl border border-slate-800 bg-[#101827] p-5"
              >

                <item.icon
                  size={24}
                  className="mb-4 text-blue-400"
                />

                <p className="text-sm text-slate-400">
                  {item.label}
                </p>

                <h3 className="mt-3 break-words text-xl font-semibold">
                  {formatValue(item.value)}
                </h3>

              </div>

            ))}

          </section>

          <section className="rounded-xl border border-slate-800 bg-[#101827] p-5">

            <div className="flex items-center gap-3">

              <BarChart3
                size={24}
                className="text-blue-400"
              />

              <div>

                <h2 className="font-semibold">
                  Explanation Method
                </h2>

                <p className="mt-2 text-sm text-slate-400">
                  {formatValue(report.method)}
                </p>

                <p className="mt-1 text-xs text-slate-500">
                  Generated: {formatValue(
                    report.generated_at
                  )}
                </p>

              </div>

            </div>

          </section>

          <ShapFeatureImportance data={features} />

          <ShapContributionChart data={features} />

          <section className="rounded-xl border border-slate-800 bg-[#101827] p-5">

            <div className="mb-5 flex flex-wrap items-center justify-between gap-4">

              <h2 className="text-lg font-semibold">
                Feature Importance Ranking
              </h2>

              <input
                value={search}
                onChange={(event) =>
                  setSearch(event.target.value)
                }
                placeholder="Search features..."
                aria-label="Search SHAP features"
                className="rounded-lg border border-slate-700 bg-[#080d17] px-4 py-2 text-sm outline-none"
              />

            </div>

            <div className="max-h-[500px] overflow-auto">

              <table className="w-full text-left text-sm">

                <thead className="sticky top-0 border-b border-slate-800 bg-[#101827] text-xs text-slate-400">

                  <tr>
                    <th className="p-3">Rank</th>
                    <th className="p-3">Feature</th>
                    <th className="p-3">Absolute SHAP</th>
                    <th className="p-3">Signed SHAP</th>
                    <th className="p-3">Importance</th>
                  </tr>

                </thead>

                <tbody>

                  {filteredFeatures.map((item) => (

                    <tr
                      key={item.feature}
                      className="border-b border-slate-800/60"
                    >

                      <td className="p-3">
                        {item.rank}
                      </td>

                      <td className="p-3 font-medium">
                        {formatLabel(item.feature)}
                      </td>

                      <td className="p-3">
                        {item.mean_absolute_shap.toFixed(6)}
                      </td>

                      <td className={`p-3 ${
                        item.mean_signed_shap >= 0
                          ? 'text-emerald-400'
                          : 'text-red-400'
                      }`}>
                        {item.mean_signed_shap.toFixed(6)}
                      </td>

                      <td className="p-3">
                        {item.importance_percent.toFixed(2)}%
                      </td>

                    </tr>

                  ))}

                </tbody>

              </table>

              {filteredFeatures.length === 0 && (

                <p className="p-4 text-sm text-slate-400">
                  No matching features found.
                </p>

              )}

            </div>

          </section>

          <section className="rounded-xl border border-slate-800 bg-[#101827] p-5">

            <div className="flex flex-wrap items-center justify-between gap-4">

              <div>

                <h2 className="text-lg font-semibold">
                  Individual Prediction Explanations
                </h2>

                <p className="mt-2 text-sm text-slate-400">
                  Inspect individual saved explanations.
                </p>

              </div>

              {samples.length > 0 && (

                <select
                  value={sampleIndex}
                  onChange={(event) =>
                    setSampleIndex(
                      Number(event.target.value)
                    )
                  }
                  aria-label="Select explained observation"
                  className="rounded-lg border border-slate-700 bg-[#080d17] px-4 py-2 text-sm"
                >

                  {samples.map((sample, index) => (

                    <option
                      key={index}
                      value={index}
                    >

                      Sample {index + 1}

                      {typeof sample.symbol === 'string'
                        ? ` — ${sample.symbol}`
                        : ''}

                      {typeof sample.date === 'string'
                        ? ` — ${sample.date}`
                        : ''}

                    </option>

                  ))}

                </select>

              )}

            </div>

            {selectedSample ? (

              <div className="mt-5">

                <SignalTable
                  title="Selected Sample Explanation"
                  data={selectedSample}
                />

                <details className="mt-4">

                  <summary className="cursor-pointer text-sm text-slate-400">
                    View Raw Sample
                  </summary>

                  <pre className="mt-4 max-h-96 overflow-auto text-xs text-slate-400">
                    {JSON.stringify(
                      selectedSample,
                      null,
                      2
                    )}
                  </pre>

                </details>

              </div>

            ) : (

              <p className="mt-5 text-sm text-slate-500">
                No individual explanations available.
              </p>

            )}

          </section>

          <details className="rounded-xl border border-slate-800 bg-[#101827] p-5">

            <summary className="cursor-pointer text-sm text-slate-400">
              View Complete SHAP Report
            </summary>

            <pre className="mt-4 max-h-96 overflow-auto text-xs text-slate-400">
              {JSON.stringify(report, null, 2)}
            </pre>

          </details>

        </>

      )}

      <p className="text-xs leading-relaxed text-slate-500">
        SHAP explains model behavior relative to a
        reference distribution. Feature contributions
        do not establish causation or guarantee
        future market performance.
      </p>

    </div>
  )
}
