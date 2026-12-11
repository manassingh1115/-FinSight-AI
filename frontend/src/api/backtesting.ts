
import api from './client'

export type BacktestHorizon = 1 | 5 | 10

export type TradeOutcome =
  | 'all'
  | 'winning'
  | 'losing'
  | 'breakeven'

export interface BacktestMetrics {
  initial_capital: number
  final_capital: number
  net_profit: number
  total_return_percent: number
  maximum_drawdown_percent: number
  annualized_volatility_percent: number
  sharpe_ratio: number | null
  total_trades: number
  winning_trades: number
  win_rate_percent: number
  total_transaction_costs: number
  total_slippage_costs: number
}

export interface BacktestReport {
  status: string
  horizon: BacktestHorizon
  currency: string
  strategy: unknown
  configuration: Record<string, unknown>
  metrics: BacktestMetrics
}

export interface EquityPoint {
  date: string
  cash: number
  invested_value: number
  equity: number
  open_positions: number
  cumulative_return_percent: number
  drawdown_percent: number
}

export interface EquityResponse {
  status: string
  horizon: BacktestHorizon
  currency: string
  total_records: number
  data: EquityPoint[]
  methodology: string
}

export interface Trade {
  symbol: string
  signal_date: string
  entry_date: string
  exit_date: string
  quantity: number
  entry_price: number
  exit_price: number
  probability: number
  net_profit: number
  return_percent: number
  fees: number
  slippage_cost: number
}

export interface TradeResponse {
  status: string
  horizon: BacktestHorizon
  total_trades: number
  filtered_trades: number
  offset: number
  limit: number
  data: Trade[]
}

export interface StockPerformance {
  symbol: string
  total_trades: number
  winning_trades: number
  losing_trades: number
  breakeven_trades: number
  win_rate_percent: number
  net_profit: number
  average_trade_return_percent: number
}

export interface StockResponse {
  horizon: BacktestHorizon
  currency?: string
  total_stocks: number
  data: StockPerformance[]
}

export interface BacktestStatus {
  status: string
  horizons: {
    horizon: BacktestHorizon
    available: boolean
    artifacts: {
      report: boolean
      equity: boolean
      trades: boolean
    }
  }[]
}

export const backtestingApi = {

  async getStatus() {
    const response =
      await api.get<BacktestStatus>(
        '/backtesting/status'
      )

    return response.data
  },

  async getReport(horizon: BacktestHorizon) {
    const response =
      await api.get<BacktestReport>(
        `/backtesting/report/${horizon}`
      )

    return response.data
  },

  async getEquity(horizon: BacktestHorizon) {
    const response =
      await api.get<EquityResponse>(
        `/backtesting/equity/${horizon}`
      )

    return response.data
  },

  async getTrades(
    horizon: BacktestHorizon,
    outcome: TradeOutcome = 'all',
    symbol = '',
    offset = 0,
    limit = 20
  ) {

    const response =
      await api.get<TradeResponse>(
        `/backtesting/trades/${horizon}`,
        {
          params: {
            outcome,
            symbol: symbol || undefined,
            offset,
            limit
          }
        }
      )

    return response.data
  },

  async getStocks(horizon: BacktestHorizon) {

    const response =
      await api.get<StockResponse>(
        `/backtesting/stocks/${horizon}`
      )

    return response.data
  },

  async exportTrades(horizon: BacktestHorizon) {

    const response = await api.get(
      `/backtesting/export/${horizon}`,
      {
        responseType: 'blob'
      }
    )

    const url = URL.createObjectURL(
      new Blob([response.data], {
        type: 'text/csv'
      })
    )

    const link = document.createElement('a')

    link.href = url
    link.download = `finsight_trades_${horizon}d.csv`

    document.body.appendChild(link)
    link.click()
    link.remove()

    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
}
