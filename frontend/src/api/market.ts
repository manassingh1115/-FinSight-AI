
import api from './client'

export type MarketPeriod =
  | '1mo'
  | '3mo'
  | '6mo'
  | '1y'
  | '2y'
  | '5y'

export interface Candle {
  time: string
  open: number
  high: number
  low: number
  close: number
  volume: number | null
}

export interface MarketHistory {
  symbol: string
  period: MarketPeriod
  currency: string | null
  price: number
  previous_close: number | null
  change: number | null
  change_percent: number | null
  open: number
  high: number
  low: number
  volume: number | null
  last_updated: string
  price_type: string
  source: string
  records: number
  data: Candle[]
}

export const marketApi = {
  async getHistory(
    symbol: string,
    period: MarketPeriod = '6mo'
  ) {
    const response = await api.get<MarketHistory>(
      `/explorer/history/${encodeURIComponent(symbol)}`,
      {
        params: { period },
        timeout: 60000,
      }
    )

    return response.data
  },
}
