
import api from './client'

import type { Currency } from './portfolio'

export type HistoryPeriod =
  | '1mo'
  | '3mo'
  | '6mo'
  | '1y'
  | '2y'

export interface HistoryPoint {
  date: string
  invested_amount: number
  portfolio_value: number | null
  profit_loss: number | null
  return_percent: number | null
  valued_investment: number
  valued_market_value: number
  active_holdings: number
  valued_holdings: number
  status: 'complete' | 'partial'
}

export interface HistorySummary {
  start_date: string
  end_date: string
  total_records: number
  complete_records: number
  latest_investment: number
  latest_portfolio_value: number | null
  latest_profit_loss: number | null
  latest_return_percent: number | null
  highest_portfolio_value: number | null
  lowest_portfolio_value: number | null
}

export interface PortfolioHistoryResponse {
  portfolio_id: number
  portfolio_name: string
  status: 'complete' | 'partial' | 'empty' | 'unavailable'
  currency: Currency
  period: HistoryPeriod
  summary: HistorySummary | null
  data: HistoryPoint[]
  unavailable: {
    symbol: string
    error: string
  }[]
  methodology?: string
  limitations?: string[]
  source?: string
}

export const portfolioHistoryApi = {

  async getHistory(
    portfolioId: number,
    period: HistoryPeriod = '1y'
  ) {

    const response =
      await api.get<PortfolioHistoryResponse>(
        `/portfolios/${portfolioId}/history`,
        {
          params: { period }
        }
      )

    return response.data
  }
}
