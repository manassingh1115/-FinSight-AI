
import { useState } from 'react'

import {
  useQuery,
  useMutation,
  useQueryClient,
} from '@tanstack/react-query'

import {
  Bookmark,
  Plus,
  RefreshCw,
  Trash2,
  TrendingUp,
  TrendingDown,
  Pencil,
} from 'lucide-react'

import { watchlistApi } from '../api/watchlist'
import { getApiError } from '../api/client'

import LoadingState from '../components/LoadingState'
import ErrorState from '../components/ErrorState'

import WatchlistTable from '../components/WatchlistTable'
import type {
  WatchlistStock,
} from '../components/WatchlistTable'

import AddStockModal from '../components/AddStockModal'

type RecordData = Record<string, unknown>

interface WatchlistItem {
  id: number
  name: string
  description: string
}

function asRecord(value: unknown): RecordData {
  return value !== null &&
    typeof value === 'object' &&
    !Array.isArray(value)
    ? value as RecordData
    : {}
}

function getArray(
  value: unknown,
  keys: string[]
): unknown[] {

  if (Array.isArray(value)) return value

  const record = asRecord(value)

  for (const key of keys) {

    if (Array.isArray(record[key])) {
      return record[key] as unknown[]
    }

    const nested = asRecord(record[key])

    for (const nestedKey of keys) {
      if (Array.isArray(nested[nestedKey])) {
        return nested[nestedKey] as unknown[]
      }
    }
  }

  return []
}

function parseWatchlists(
  value: unknown
): WatchlistItem[] {

  return getArray(
    value,
    ['watchlists', 'data', 'items', 'results']
  )
    .map(asRecord)
    .filter((item) =>
      typeof (item.id ?? item.watchlist_id) === 'number' &&
      typeof item.name === 'string'
    )
    .map((item) => ({
      id: Number(item.id ?? item.watchlist_id),
      name: String(item.name),
      description:
        typeof item.description === 'string'
          ? item.description
          : '',
    }))
}

function firstNumber(
  ...values: unknown[]
): number | undefined {

  for (const value of values) {
    if (
      typeof value === 'number' &&
      Number.isFinite(value)
    ) {
      return value
    }
  }

  return undefined
}

function firstString(
  ...values: unknown[]
): string | undefined {

  for (const value of values) {
    if (
      typeof value === 'string' &&
      value.trim()
    ) {
      return value
    }
  }

  return undefined
}

function parseStocks(
  value: unknown
): WatchlistStock[] {

  return getArray(
    value,
    [
      'stocks',
      'items',
      'data',
      'performance',
      'watchlist',
      'results',
    ]
  )
    .map((value) => {

      const item = asRecord(value)
      const stock = asRecord(item.stock)
      const quote = asRecord(item.quote)

      return {

        symbol: firstString(
          typeof value === 'string'
            ? value
            : undefined,
          item.symbol,
          stock.symbol,
          item.ticker
        ) ?? '',

        name: firstString(
          item.name,
          item.company_name,
          stock.name,
          quote.name
        ),

        price: firstNumber(
          item.current_price,
          item.price,
          item.latest_price,
          quote.price,
          stock.price
        ),

        changePercent: firstNumber(
          item.change_percent,
          item.change_percentage,
          item.daily_change_percent,
          quote.change_percent
        ),

        currency: firstString(
          item.currency,
          quote.currency,
          stock.currency
        ),

      }

    })
    .filter((item) => item.symbol.length > 0)
}

export default function Watchlist() {

  const queryClient = useQueryClient()

  const [selectedId, setSelectedId] =
    useState<number | null>(null)

  const [name, setName] = useState('')
  const [description, setDescription] = useState('')

  const [editing, setEditing] = useState(false)
  const [showAddStock, setShowAddStock] = useState(false)

  const [actionError, setActionError] = useState('')

  const listsQuery = useQuery({
    queryKey: ['watchlists'],
    queryFn: watchlistApi.getAll,
    retry: false,
  })

  const watchlists = parseWatchlists(listsQuery.data)

  const activeList =
    watchlists.find((item) => item.id === selectedId)
    ?? watchlists[0]

  const activeId = activeList?.id ?? null

  const detailsQuery = useQuery({

    queryKey: ['watchlist-details', activeId],

    queryFn: () =>
      watchlistApi.getById(activeId!),

    enabled: activeId !== null,

    retry: false,

  })

  const performanceQuery = useQuery({

    queryKey: ['watchlist-performance', activeId],

    queryFn: () =>
      watchlistApi.getPerformance(activeId!),

    enabled: activeId !== null,

    staleTime: 60000,

    retry: false,

  })

  const refresh = async () => {

    await Promise.all([
      queryClient.invalidateQueries({
        queryKey: ['watchlists'],
      }),

      queryClient.invalidateQueries({
        queryKey: ['watchlist-details'],
      }),

      queryClient.invalidateQueries({
        queryKey: ['watchlist-performance'],
      }),
    ])

  }

  const createMutation = useMutation({

    mutationFn: () =>
      watchlistApi.create({
        name: name.trim(),
        description: description.trim(),
      }),

    onSuccess: async () => {

      setName('')
      setDescription('')
      setActionError('')

      await refresh()

    },

    onError: (error) =>
      setActionError(getApiError(error)),

  })

  const updateMutation = useMutation({

    mutationFn: (id: number) =>
      watchlistApi.update(id, {
        name: name.trim(),
        description: description.trim(),
      }),

    onSuccess: async () => {

      setEditing(false)
      setName('')
      setDescription('')
      setActionError('')

      await refresh()

    },

    onError: (error) =>
      setActionError(getApiError(error)),

  })

  const deleteMutation = useMutation({

    mutationFn: watchlistApi.remove,

    onSuccess: async () => {

      setSelectedId(null)
      setEditing(false)
      setName('')
      setDescription('')
      setActionError('')

      await refresh()

    },

    onError: (error) =>
      setActionError(getApiError(error)),

  })

  const addMutation = useMutation({

    mutationFn: (
      payload: { id: number; symbol: string }
    ) =>
      watchlistApi.addStock(
        payload.id,
        payload.symbol
      ),

    onSuccess: async () => {

      setShowAddStock(false)
      setActionError('')

      await refresh()

    },

    onError: (error) =>
      setActionError(getApiError(error)),

  })

  const removeMutation = useMutation({

    mutationFn: (
      payload: { id: number; symbol: string }
    ) =>
      watchlistApi.removeStock(
        payload.id,
        payload.symbol
      ),

    onSuccess: async () => {

      setActionError('')
      await refresh()

    },

    onError: (error) =>
      setActionError(getApiError(error)),

  })

  const pending =
    createMutation.isPending ||
    updateMutation.isPending ||
    deleteMutation.isPending ||
    addMutation.isPending ||
    removeMutation.isPending

  const detailStocks = parseStocks(detailsQuery.data)

  const performanceStocks = parseStocks(
    performanceQuery.data
  )

  const performanceMap = new Map(
    performanceStocks.map((stock) => [
      stock.symbol,
      stock,
    ])
  )

  const stocks = detailStocks.map((stock) => {

    const performance = performanceMap.get(
      stock.symbol
    )

    return {
      symbol: stock.symbol,
      name: performance?.name ?? stock.name,
      price: performance?.price ?? stock.price,
      changePercent:
        performance?.changePercent ??
        stock.changePercent,
      currency:
        performance?.currency ?? stock.currency,
    }

  })

  const advancing = stocks.filter(
    (stock) => (stock.changePercent ?? 0) > 0
  ).length

  const declining = stocks.filter(
    (stock) => (stock.changePercent ?? 0) < 0
  ).length

  return (
    <div className="space-y-6">

      <section className="flex flex-wrap items-center justify-between gap-4">

        <div>

          <div className="mb-2 flex items-center gap-2 text-sm text-blue-400">
            <Bookmark size={20} />
            PERSONAL MARKET TRACKING
          </div>

          <h1 className="text-3xl font-bold">
            My Watchlists
          </h1>

          <p className="mt-2 text-sm text-slate-400">
            Create watchlists and monitor selected stocks.
          </p>

        </div>

        <button
          onClick={() => void refresh()}
          disabled={pending}
          className="flex items-center gap-2 rounded-lg border border-slate-700 px-4 py-2 text-sm"
        >

          <RefreshCw
            size={17}
            className={
              performanceQuery.isFetching ||
              listsQuery.isFetching
                ? 'animate-spin'
                : ''
            }
          />

          Refresh

        </button>

      </section>

      <section className="rounded-xl border border-slate-800 bg-[#101827] p-5">

        <h2 className="mb-4 font-semibold">
          {editing ? 'Edit Watchlist' : 'Create Watchlist'}
        </h2>

        <form
          className="flex flex-wrap gap-3"
          onSubmit={(event) => {

            event.preventDefault()
            setActionError('')

            if (!name.trim() || pending) return

            if (editing && activeId !== null) {
              updateMutation.mutate(activeId)
            } else {
              createMutation.mutate()
            }

          }}
        >

          <input
            value={name}
            maxLength={100}
            required
            disabled={pending}
            onChange={(event) =>
              setName(event.target.value)
            }
            placeholder="Watchlist name"
            aria-label="Watchlist name"
            className="min-w-48 flex-1 rounded-lg border border-slate-700 bg-[#080d17] px-4 py-3 text-sm outline-none"
          />

          <input
            value={description}
            maxLength={1000}
            disabled={pending}
            onChange={(event) =>
              setDescription(event.target.value)
            }
            placeholder="Description (optional)"
            aria-label="Watchlist description"
            className="min-w-48 flex-1 rounded-lg border border-slate-700 bg-[#080d17] px-4 py-3 text-sm outline-none"
          />

          <button
            type="submit"
            disabled={pending || !name.trim()}
            className="flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-3 text-sm disabled:opacity-50"
          >

            <Plus size={17} />

            {editing ? 'Save Changes' : 'Create'}

          </button>

          {editing && (

            <button
              type="button"
              disabled={pending}
              onClick={() => {
                setEditing(false)
                setName('')
                setDescription('')
              }}
              className="rounded-lg border border-slate-700 px-4 py-2 text-sm"
            >
              Cancel
            </button>

          )}

        </form>

      </section>

      {actionError && !showAddStock && (

        <div
          role="alert"
          className="rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-400"
        >
          {actionError}
        </div>

      )}

      {listsQuery.isLoading && (

        <LoadingState message="Loading watchlists..." />

      )}

      {listsQuery.isError && (

        <ErrorState
          message={getApiError(listsQuery.error)}
          onRetry={() => void listsQuery.refetch()}
        />

      )}

      {listsQuery.isSuccess && watchlists.length === 0 && (

        <section className="rounded-xl border border-slate-800 bg-[#101827] p-10 text-center">

          <Bookmark
            size={40}
            className="mx-auto mb-4 text-slate-500"
          />

          <h2 className="font-semibold">
            No watchlists found
          </h2>

          <p className="mt-2 text-sm text-slate-400">
            Create your first watchlist above.
          </p>

        </section>

      )}

      {activeList && (

        <>

          <section className="rounded-xl border border-slate-800 bg-[#101827] p-5">

            <div className="flex flex-wrap items-center justify-between gap-4">

              <select
                value={activeList.id}
                disabled={pending}
                aria-label="Select watchlist"
                onChange={(event) => {

                  setSelectedId(Number(event.target.value))
                  setEditing(false)
                  setName('')
                  setDescription('')
                  setActionError('')

                }}
                className="rounded-lg border border-slate-700 bg-[#080d17] px-4 py-3 text-sm"
              >

                {watchlists.map((item) => (

                  <option
                    key={item.id}
                    value={item.id}
                  >
                    {item.name}
                  </option>

                ))}

              </select>

              <div className="flex flex-wrap gap-2">

                <button
                  disabled={pending}
                  onClick={() => {

                    setName(activeList.name)
                    setDescription(activeList.description)
                    setEditing(true)
                    setActionError('')

                  }}
                  className="flex items-center gap-2 rounded-lg border border-slate-700 px-4 py-2 text-sm"
                >
                  <Pencil size={16} />
                  Edit
                </button>

                <button
                  disabled={pending}
                  onClick={() => {

                    if (
                      window.confirm(
                        `Delete watchlist "${activeList.name}"?`
                      )
                    ) {
                      deleteMutation.mutate(activeList.id)
                    }

                  }}
                  className="flex items-center gap-2 rounded-lg bg-red-500/10 px-4 py-2 text-sm text-red-400"
                >
                  <Trash2 size={16} />
                  Delete
                </button>

                <button
                  disabled={pending}
                  onClick={() => {
                    setActionError('')
                    setShowAddStock(true)
                  }}
                  className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm"
                >
                  <Plus size={17} />
                  Add Stock
                </button>

              </div>

            </div>

            <p className="mt-3 text-sm text-slate-400">
              {activeList.description || 'No description'}
            </p>

          </section>

          <section className="grid gap-4 sm:grid-cols-3">

            {[
              {
                label: 'Tracked Stocks',
                value: stocks.length,
                icon: Bookmark,
                color: 'text-blue-400',
              },
              {
                label: 'Advancing',
                value: advancing,
                icon: TrendingUp,
                color: 'text-emerald-400',
              },
              {
                label: 'Declining',
                value: declining,
                icon: TrendingDown,
                color: 'text-red-400',
              },
            ].map((item) => (

              <div
                key={item.label}
                className="rounded-xl border border-slate-800 bg-[#101827] p-5"
              >

                <item.icon
                  size={24}
                  className={item.color}
                />

                <p className="mt-4 text-sm text-slate-400">
                  {item.label}
                </p>

                <h3 className={`mt-2 text-3xl font-bold ${item.color}`}>
                  {detailsQuery.isSuccess
                    ? item.value
                    : '—'}
                </h3>

              </div>

            ))}

          </section>

          {detailsQuery.isLoading && (

            <LoadingState message="Loading stocks..." />

          )}

          {detailsQuery.isError && (

            <ErrorState
              message={getApiError(detailsQuery.error)}
              onRetry={() => void detailsQuery.refetch()}
            />

          )}

          {performanceQuery.isError && (

            <p className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-4 text-sm text-amber-400">
              Market performance data is unavailable.
              You can still manage your watchlist.
            </p>

          )}

          {detailsQuery.isSuccess && (

            <WatchlistTable
              stocks={stocks}
              disabled={pending}
              onRemove={(symbol) => {

                if (
                  activeId !== null &&
                  window.confirm(`Remove ${symbol}?`)
                ) {

                  removeMutation.mutate({
                    id: activeId,
                    symbol,
                  })

                }

              }}
            />

          )}

          <details className="rounded-xl border border-slate-800 bg-[#101827] p-5">

            <summary className="cursor-pointer text-sm text-slate-400">
              View Watchlist API Data
            </summary>

            <pre className="mt-4 max-h-96 overflow-auto text-xs text-slate-400">
              {JSON.stringify(
                {
                  watchlists: listsQuery.data,
                  details: detailsQuery.data,
                  performance: performanceQuery.data,
                },
                null,
                2
              )}
            </pre>

          </details>

        </>

      )}

      {showAddStock && activeId !== null && (

        <AddStockModal
          pending={addMutation.isPending}
          error={actionError}
          onClose={() => {
            setShowAddStock(false)
            setActionError('')
          }}
          onAdd={(symbol) => {

            setActionError('')

            addMutation.mutate({
              id: activeId,
              symbol,
            })

          }}
        />

      )}

      <p className="text-xs text-slate-500">
        Market prices may be delayed.
        Watchlists are stored through the backend database API.
      </p>

    </div>
  )
}
