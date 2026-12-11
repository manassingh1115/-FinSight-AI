
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'

import {
  BrainCircuit,
  Activity,
  Database,
  RefreshCw,
  CheckCircle2,
  Clock,
} from 'lucide-react'

import { predictionApi } from '../api/predictions'

import type {
  Horizon,
  ReportAvailability,
} from '../api/predictions'

import { getApiError } from '../api/client'

import LoadingState from '../components/LoadingState'
import ErrorState from '../components/ErrorState'
import ModelPerformance from '../components/ModelPerformance'
import SignalTable from '../components/SignalTable'

type Tab =
  | 'overview'
  | 'evaluation'
  | 'walk-forward'

const tabs: {
  key: Tab
  label: string
}[] = [
  {
    key: 'overview',
    label: 'Engine Overview',
  },
  {
    key: 'evaluation',
    label: 'Model Performance',
  },
  {
    key: 'walk-forward',
    label: 'Walk-Forward Validation',
  },
]

const reports: {
  key: keyof ReportAvailability
  label: string
}[] = [
  {
    key: 'evaluation',
    label: 'Model Evaluation',
  },
  {
    key: 'walk_forward',
    label: 'Walk-Forward Validation',
  },
  {
    key: 'backtest',
    label: 'Portfolio Backtesting',
  },
  {
    key: 'risk_analysis',
    label: 'Risk Analysis',
  },
  {
    key: 'shap_classification',
    label: 'Classification Explainability',
  },
  {
    key: 'shap_regression',
    label: 'Regression Explainability',
  },
]

export default function Predictions() {

  const [horizon, setHorizon] =
    useState<Horizon>(5)

  const [tab, setTab] =
    useState<Tab>('overview')

  const status = useQuery({
    queryKey: ['prediction-status'],
    queryFn: predictionApi.getStatus,
    refetchInterval: 30000,
    retry: false,
  })

  const evaluation = useQuery({
    queryKey: ['model-evaluation', horizon],
    queryFn: () =>
      predictionApi.getEvaluation(horizon),
    enabled: tab === 'evaluation',
    staleTime: 300000,
    retry: false,
  })

  const walkForward = useQuery({
    queryKey: ['walk-forward', horizon],
    queryFn: () =>
      predictionApi.getWalkForward(horizon),
    enabled: tab === 'walk-forward',
    staleTime: 300000,
    retry: false,
  })

  const availability =
    status.data?.horizons?.[String(horizon)]

  const availableCount = reports.filter(
    (report) => availability?.[report.key]
  ).length

  const refresh = () => {
    void status.refetch()

    if (tab === 'evaluation') {
      void evaluation.refetch()
    }

    if (tab === 'walk-forward') {
      void walkForward.refetch()
    }
  }

  const isFetching =
    status.isFetching ||
    evaluation.isFetching ||
    walkForward.isFetching

  return (
    <div className="space-y-6">

      <section className="flex flex-wrap items-center justify-between gap-4">

        <div>

          <div className="mb-2 flex items-center gap-2 text-sm text-blue-400">
            <BrainCircuit size={20} />
            MACHINE LEARNING INTELLIGENCE
          </div>

          <h1 className="text-3xl font-bold">
            AI Predictions
          </h1>

          <p className="mt-2 text-sm text-slate-400">
            Model evaluation, prediction readiness
            and historical validation.
          </p>

        </div>

        <button
          onClick={refresh}
          disabled={isFetching}
          className="flex items-center gap-2 rounded-lg border border-slate-700 px-4 py-2 text-sm disabled:opacity-50"
        >
          <RefreshCw
            size={16}
            className={isFetching ? 'animate-spin' : ''}
          />
          Refresh
        </button>

      </section>

      <section className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-800 bg-[#101827] p-5">

        <div>

          <h2 className="font-semibold">
            Prediction Horizon
          </h2>

          <p className="mt-1 text-xs text-slate-400">
            Select the forecasting period
          </p>

        </div>

        <div className="flex gap-2">

          {([1, 5, 10] as Horizon[]).map((day) => (

            <button
              key={day}
              onClick={() => setHorizon(day)}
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

      </section>

      <div className="flex gap-2 overflow-x-auto border-b border-slate-800 pb-3">

        {tabs.map((item) => (

          <button
            key={item.key}
            onClick={() => setTab(item.key)}
            className={`whitespace-nowrap rounded-lg px-4 py-3 text-sm ${
              tab === item.key
                ? 'bg-blue-600 text-white'
                : 'text-slate-400 hover:bg-slate-800'
            }`}
          >
            {item.label}
          </button>

        ))}

      </div>

      {tab === 'overview' && (

        <>

          {status.isLoading && (
            <LoadingState
              message="Connecting to the AI engine..."
            />
          )}

          {status.isError && (
            <ErrorState
              message={getApiError(status.error)}
              onRetry={() => void status.refetch()}
            />
          )}

          {status.data && (

            <>

              <section className="grid gap-4 md:grid-cols-3">

                {[
                  {
                    label: 'AI Report Service',
                    value: status.data.status,
                    icon: Activity,
                  },
                  {
                    label: 'Model Registry',
                    value:
                      status.data.model_registry_available
                        ? 'Available'
                        : 'Missing',
                    icon: Database,
                  },
                  {
                    label: 'Live Inference',
                    value:
                      status.data.live_inference_verified
                        ? 'Verified'
                        : 'Pending',
                    icon: BrainCircuit,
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

                    <h3 className="mt-3 text-2xl font-semibold capitalize">
                      {item.value}
                    </h3>

                  </div>

                ))}

              </section>

              <section className="rounded-xl border border-slate-800 bg-[#101827] p-5">

                <div className="mb-4 flex justify-between">

                  <h2 className="font-semibold">
                    Available Reports
                  </h2>

                  <span className="text-sm text-slate-400">
                    {availableCount}/{reports.length}
                  </span>

                </div>

                <div className="mb-6 h-2 overflow-hidden rounded-full bg-slate-800">

                  <div
                    className="h-full rounded-full bg-blue-500"
                    style={{
                      width: `${availableCount / reports.length * 100}%`,
                    }}
                  />

                </div>

                <div className="space-y-3">

                  {reports.map((report) => {

                    const available =
                      availability?.[report.key]

                    return (

                      <div
                        key={report.key}
                        className="flex items-center justify-between rounded-lg border border-slate-800 bg-[#080d17] p-4"
                      >

                        <span className="text-sm">
                          {report.label}
                        </span>

                        <span className={`flex items-center gap-2 text-xs ${
                          available
                            ? 'text-emerald-400'
                            : 'text-amber-400'
                        }`}>

                          {available
                            ? <CheckCircle2 size={16} />
                            : <Clock size={16} />}

                          {available
                            ? 'Available'
                            : 'Not generated'}

                        </span>

                      </div>

                    )
                  })}

                </div>

              </section>

            </>

          )}

        </>

      )}

      {tab === 'evaluation' && (

        <>

          {evaluation.isLoading && (
            <LoadingState
              message="Loading model evaluation..."
            />
          )}

          {evaluation.isError && (
            <ErrorState
              message={getApiError(evaluation.error)}
              onRetry={() => void evaluation.refetch()}
            />
          )}

          {evaluation.data && !evaluation.isError && (

            <>

              <ModelPerformance
                data={evaluation.data}
              />

              <SignalTable
                title="Held-Out Test Results"
                data={evaluation.data.test_results}
              />

              <SignalTable
                title="Baseline Model Results"
                data={evaluation.data.test_baselines}
              />

              <SignalTable
                title="Performance Gap Analysis"
                data={evaluation.data.performance_gap}
              />

            </>

          )}

        </>

      )}

      {tab === 'walk-forward' && (

        <>

          {walkForward.isLoading && (
            <LoadingState
              message="Loading walk-forward validation..."
            />
          )}

          {walkForward.isError && (
            <ErrorState
              message={getApiError(walkForward.error)}
              onRetry={() => void walkForward.refetch()}
            />
          )}

          {walkForward.data && !walkForward.isError && (

            <>

              <SignalTable
                title="Walk-Forward Validation Results"
                data={walkForward.data}
              />

              <details className="rounded-xl border border-slate-800 bg-[#101827] p-5">

                <summary className="cursor-pointer text-sm text-slate-400">
                  View Raw Validation Report
                </summary>

                <pre className="mt-4 max-h-96 overflow-auto text-xs text-slate-400">
                  {JSON.stringify(
                    walkForward.data,
                    null,
                    2
                  )}
                </pre>

              </details>

            </>

          )}

        </>

      )}

      <p className="text-xs text-slate-500">
        AI model outputs are provided for analytical
        and educational purposes. Historical results
        do not guarantee future market performance.
      </p>

    </div>
  )
}
