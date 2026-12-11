import PortfolioHistory from '../components/PortfolioHistory'

import { useState } from 'react'

import {
  useQuery,
  useMutation,
  useQueryClient
} from '@tanstack/react-query'

import {
  Wallet,
  Plus,
  Pencil,
  Trash2,
  RefreshCw,
  TrendingUp,
  TrendingDown
} from 'lucide-react'

import { portfolioApi } from '../api/portfolio'

import type {
  Portfolio as PortfolioType,
  PortfolioCreate,
  HoldingCreate,
  ValuedHolding
} from '../api/portfolio'
import PortfolioSummary from '../components/PortfolioSummary'
import PortfolioCharts from '../components/PortfolioCharts'
import PortfolioHoldings from '../components/PortfolioHoldings'
import PortfolioForm from '../components/PortfolioForm'
import HoldingForm from '../components/HoldingForm'

import {
  formatCurrency,
  formatPercent,
  getProfitColor
} from '../utils/portfolio'


function errorMessage(error: unknown): string {

  if (error && typeof error === 'object') {

    const value = error as {
      response?: {
        data?: {
          detail?: unknown
        }
      }
      message?: string
    }

    const detail = value.response?.data?.detail

    if (typeof detail === 'string') {
      return detail
    }

    if (Array.isArray(detail)) {
      return detail.map(item =>
        typeof item?.msg === 'string'
          ? item.msg
          : 'Invalid input'
      ).join(', ')
    }

    if (value.message) {
      return value.message
    }
  }

  return 'An unexpected error occurred.'
}


type PortfolioDialog =
  | { mode: 'create' }
  | { mode: 'edit'; portfolio: PortfolioType }
  | null

type HoldingDialog =
  | { mode: 'create'; portfolioId: number }
  | {
      mode: 'edit'
      portfolioId: number
      holding: ValuedHolding
    }
  | null


export default function Portfolio() {

  const queryClient = useQueryClient()

  const [selectedId, setSelectedId] =
    useState<number | null>(null)

  const [portfolioDialog, setPortfolioDialog] =
    useState<PortfolioDialog>(null)

  const [holdingDialog, setHoldingDialog] =
    useState<HoldingDialog>(null)

  const [actionError, setActionError] =
    useState('')


  const portfoliosQuery = useQuery({

    queryKey: ['portfolios'],

    queryFn: portfolioApi.getAll

  })


  const portfolios =
    portfoliosQuery.data?.portfolios ?? []


  const selectedPortfolio =
    portfolios.find(item => item.id === selectedId)
    ?? portfolios[0]


  const portfolioId =
    selectedPortfolio?.id ?? 0


  const analyticsQuery = useQuery({

    queryKey: ['portfolio-analytics', portfolioId],

    queryFn: () =>
      portfolioApi.getAnalytics(portfolioId),

    enabled: portfolioId > 0,

    staleTime: 60000

  })


  const analytics = analyticsQuery.data


  async function invalidatePortfolio(id: number) {

    await Promise.all([

      queryClient.invalidateQueries({
        queryKey: ['portfolios']
      }),

      queryClient.invalidateQueries({
        queryKey: ['portfolio-analytics', id]
      }),
      queryClient.invalidateQueries({
        queryKey: ['portfolio-history', id]
      })

    ])
  }


  const savePortfolio = useMutation({

    mutationFn: async (payload: PortfolioCreate) => {

      if (portfolioDialog?.mode === 'edit') {

        return portfolioApi.update(
          portfolioDialog.portfolio.id,
          payload
        )
      }

      return portfolioApi.create(payload)
    },

    onSuccess: async result => {

      setSelectedId(result.id)

      setPortfolioDialog(null)

      setActionError('')

      await invalidatePortfolio(result.id)
    }
  })


  const deletePortfolio = useMutation({

    mutationFn: portfolioApi.remove,

    onSuccess: async (_, id) => {

      setSelectedId(null)

      setActionError('')

      await invalidatePortfolio(id)

      queryClient.removeQueries({
        queryKey: ['portfolio-analytics', id],
        exact: true
      })
    },

    onError: error =>
      setActionError(errorMessage(error))
  })


  const saveHolding = useMutation({

    mutationFn: async (payload: HoldingCreate) => {

      if (!holdingDialog) {
        throw new Error('No holding form selected')
      }

      const id = holdingDialog.portfolioId

      if (holdingDialog.mode === 'edit') {

        await portfolioApi.updateHolding(
          id,
          holdingDialog.holding.id,
          payload
        )

      } else {

        await portfolioApi.addHolding(id, payload)
      }

      return id
    },

    onSuccess: async id => {

      setHoldingDialog(null)

      setActionError('')

      await invalidatePortfolio(id)
    }
  })


  const deleteHolding = useMutation({

    mutationFn: ({
      portfolioId,
      holdingId
    }: {
      portfolioId: number
      holdingId: number
    }) => portfolioApi.removeHolding(
      portfolioId,
      holdingId
    ),

    onSuccess: async (_, variables) => {

      setActionError('')

      await invalidatePortfolio(
        variables.portfolioId
      )
    },

    onError: error =>
      setActionError(errorMessage(error))
  })


  const pending =
    savePortfolio.isPending ||
    deletePortfolio.isPending ||
    saveHolding.isPending ||
    deleteHolding.isPending


  function openPortfolioForm(
    portfolio?: PortfolioType
  ) {

    savePortfolio.reset()

    setPortfolioDialog(
      portfolio
        ? { mode: 'edit', portfolio }
        : { mode: 'create' }
    )
  }


  function openHoldingForm(
    holding?: ValuedHolding
  ) {

    saveHolding.reset()

    setHoldingDialog(
      holding
        ? {
            mode: 'edit',
            portfolioId,
            holding
          }
        : {
            mode: 'create',
            portfolioId
          }
    )
  }


  return (

    <div className="space-y-6">

      <header className="flex flex-wrap items-center justify-between gap-4">

        <div>

          <h1 className="text-3xl font-bold text-white">
            Portfolio Analytics
          </h1>

          <p className="mt-2 text-slate-400">
            Manage investments and monitor portfolio performance.
          </p>

        </div>

        <button
          onClick={() => openPortfolioForm()}
          disabled={pending}
          className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-3 font-medium text-white disabled:opacity-50"
        >
          <Plus size={18} />
          New Portfolio
        </button>

      </header>


      {actionError && (

        <div
          role="alert"
          className="rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-red-400"
        >
          {actionError}
        </div>

      )}


      {portfoliosQuery.isPending && (

        <div className="rounded-xl bg-slate-900 p-8 text-center text-slate-400">
          Loading portfolios...
        </div>

      )}


      {portfoliosQuery.isError && (

        <div className="rounded-xl bg-slate-900 p-6">

          <p className="text-red-400">
            {errorMessage(portfoliosQuery.error)}
          </p>

          <button
            onClick={() => portfoliosQuery.refetch()}
            className="mt-4 rounded-lg bg-slate-800 px-4 py-2 text-white"
          >
            Retry
          </button>

        </div>

      )}


      {portfoliosQuery.isSuccess &&
        portfolios.length === 0 && (

        <div className="rounded-xl border border-slate-800 bg-slate-900 p-16 text-center">

          <Wallet
            size={48}
            className="mx-auto mb-5 text-blue-400"
          />

          <h2 className="text-xl font-semibold text-white">
            Create your first portfolio
          </h2>

          <p className="mt-2 text-slate-400">
            Add stocks and start tracking investment performance.
          </p>

          <button
            onClick={() => openPortfolioForm()}
            className="mt-6 rounded-lg bg-blue-600 px-5 py-3 text-white"
          >
            Create Portfolio
          </button>

        </div>

      )}


      {selectedPortfolio && (

        <>

          <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">

            <div className="flex flex-wrap items-center justify-between gap-4">

              <div className="min-w-0 flex-1">

                <label
                  htmlFor="portfolio-select"
                  className="mb-2 block text-sm text-slate-400"
                >
                  Select Portfolio
                </label>

                <select
                  id="portfolio-select"
                  value={portfolioId}
                  disabled={pending}
                  onChange={event =>
                    setSelectedId(Number(event.target.value))
                  }
                  className="w-full max-w-md rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 text-white"
                >

                  {portfolios.map(item => (

                    <option
                      key={item.id}
                      value={item.id}
                    >
                      {item.name} ({item.currency})
                    </option>

                  ))}

                </select>

              </div>

              <div className="flex flex-wrap gap-2">

                <button
                  disabled={pending || analyticsQuery.isFetching}
                  onClick={() => analyticsQuery.refetch()}
                  className="flex items-center gap-2 rounded-lg bg-slate-800 px-4 py-2 text-white disabled:opacity-50"
                >
                  <RefreshCw
                    size={16}
                    className={
                      analyticsQuery.isFetching
                        ? 'animate-spin'
                        : ''
                    }
                  />
                  Refresh
                </button>

                <button
                  disabled={pending}
                  onClick={() =>
                    openPortfolioForm(selectedPortfolio)
                  }
                  className="flex items-center gap-2 rounded-lg bg-slate-800 px-4 py-2 text-white"
                >
                  <Pencil size={16} />
                  Edit
                </button>

                <button
                  disabled={pending}
                  onClick={() => {

                    if (window.confirm(
                      `Delete ${selectedPortfolio.name} and all its holdings?`
                    )) {

                      deletePortfolio.mutate(portfolioId)
                    }
                  }}
                  className="flex items-center gap-2 rounded-lg bg-red-500/10 px-4 py-2 text-red-400 disabled:opacity-50"
                >
                  <Trash2 size={16} />
                  Delete
                </button>

              </div>

            </div>

            <p className="mt-4 text-sm text-slate-400">
              {selectedPortfolio.description ||
                'No portfolio description'}
            </p>

          </section>


          {analyticsQuery.isPending && (

            <div className="rounded-xl bg-slate-900 p-8 text-center text-slate-400">
              Calculating portfolio valuation...
            </div>

          )}


          {analyticsQuery.isError && (

            <div className="rounded-xl bg-slate-900 p-6">

              <p className="text-red-400">
                {errorMessage(analyticsQuery.error)}
              </p>

              <button
                onClick={() => analyticsQuery.refetch()}
                className="mt-4 rounded-lg bg-slate-800 px-4 py-2 text-white"
              >
                Retry Valuation
              </button>

            </div>

          )}


          {analytics && (

            <>

              <PortfolioSummary analytics={analytics} />

              <PortfolioCharts analytics={analytics} />

              <PortfolioHistory portfolioId={portfolioId} />


              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">

                {[
                  {
                    title: 'Best Performing Holding',
                    holding: analytics.best_performer,
                    icon: TrendingUp
                  },
                  {
                    title: 'Worst Performing Holding',
                    holding: analytics.worst_performer,
                    icon: TrendingDown
                  }
                ].map(item => {

                  const Icon = item.icon

                  return (

                    <div
                      key={item.title}
                      className="rounded-xl border border-slate-800 bg-slate-900 p-5"
                    >

                      <div className="flex items-center justify-between">

                        <p className="text-sm text-slate-400">
                          {item.title}
                        </p>

                        <Icon
                          size={20}
                          className={getProfitColor(
                            item.holding?.return_percent
                          )}
                        />

                      </div>

                      <p className="mt-4 text-xl font-bold text-white">
                        {item.holding?.symbol ?? 'N/A'}
                      </p>

                      <p className={`mt-2 text-lg font-semibold ${getProfitColor(item.holding?.return_percent)}`}>

                        {formatPercent(
                          item.holding?.return_percent,
                          true
                        )}

                      </p>

                      <p className="mt-1 text-sm text-slate-400">

                        {formatCurrency(
                          item.holding?.profit_loss,
                          analytics.summary.currency
                        )}

                      </p>

                    </div>
                  )
                })}

              </div>


              <PortfolioHoldings
                holdings={analytics.holdings}
                currency={analytics.summary.currency}
                pending={pending}
                onAdd={() => openHoldingForm()}
                onEdit={holding => openHoldingForm(holding)}
                onRemove={holding => {

                  if (window.confirm(
                    `Remove ${holding.symbol} purchase lot?`
                  )) {

                    deleteHolding.mutate({
                      portfolioId,
                      holdingId: holding.id
                    })
                  }
                }}
              />


              {analytics.unavailable.length > 0 && (

                <section className="rounded-xl border border-amber-500/30 bg-slate-900 p-5">

                  <h2 className="font-semibold text-amber-400">
                    Unavailable Market Data
                  </h2>

                  {analytics.unavailable.map(item => (

                    <p
                      key={item.holding_id}
                      className="mt-2 text-sm text-slate-400"
                    >
                      {item.symbol}: {item.error}
                    </p>

                  ))}

                </section>

              )}


              <footer className="rounded-xl border border-slate-800 bg-slate-900 p-4 text-xs text-slate-400">

                <p>
                  Valuation: {analytics.valuation_method}
                </p>

                <p className="mt-1">
                  Returns: {analytics.return_method}
                </p>

                <p className="mt-1">
                  Source: {analytics.source}
                </p>

                <p className="mt-2">
                  For educational and analytical purposes only.
                </p>

              </footer>

            </>

          )}

        </>

      )}


      {portfolioDialog && (

        <PortfolioForm
          portfolio={
            portfolioDialog.mode === 'edit'
              ? portfolioDialog.portfolio
              : undefined
          }
          pending={savePortfolio.isPending}
          error={
            savePortfolio.isError
              ? errorMessage(savePortfolio.error)
              : undefined
          }
          onClose={() => setPortfolioDialog(null)}
          onSubmit={payload =>
            savePortfolio.mutate(payload)
          }
        />

      )}


      {holdingDialog && selectedPortfolio && (

        <HoldingForm
          currency={selectedPortfolio.currency}
          holding={
            holdingDialog.mode === 'edit'
              ? holdingDialog.holding
              : undefined
          }
          pending={saveHolding.isPending}
          error={
            saveHolding.isError
              ? errorMessage(saveHolding.error)
              : undefined
          }
          onClose={() => setHoldingDialog(null)}
          onSubmit={payload =>
            saveHolding.mutate(payload)
          }
        />

      )}

    </div>
  )
}

