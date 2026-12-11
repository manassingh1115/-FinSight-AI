
import api from './client'

export type AnalysisPeriod =
  | '1mo'
  | '3mo'
  | '6mo'
  | '1y'
  | '2y'
  | '5y'
  | '10y'
  | 'ytd'
  | 'max'

export type AnalysisReport = Record<string, unknown>

export interface IndicatorRecord {
  date: string
  [key: string]: unknown
}

export interface HistoricalIndicators {
  symbol: string
  period: string
  total_records: number
  returned_records: number
  data: IndicatorRecord[]
}

async function getReport(
  endpoint: string,
  symbol: string,
  period?: AnalysisPeriod
): Promise<AnalysisReport> {

  const response = await api.get<AnalysisReport>(
    `/analysis/${endpoint}/${encodeURIComponent(symbol)}`,
    {
      params: period ? { period } : {},
      timeout: 90000,
    }
  )

  return response.data
}

export const analysisApi = {

  getSummary(symbol: string, period: AnalysisPeriod) {
    return getReport('summary', symbol, period)
  },

  getTrend(symbol: string, period: AnalysisPeriod) {
    return getReport('trend', symbol, period)
  },

  getMomentum(symbol: string, period: AnalysisPeriod) {
    return getReport('momentum', symbol, period)
  },

  getVolatility(symbol: string, period: AnalysisPeriod) {
    return getReport('volatility', symbol, period)
  },

  getVolume(symbol: string, period: AnalysisPeriod) {
    return getReport('volume', symbol, period)
  },

  getAdvanced(symbol: string, period: AnalysisPeriod) {
    return getReport('advanced', symbol, period)
  },

  getTechnical(symbol: string, period: AnalysisPeriod) {
    return getReport('technical', symbol, period)
  },

  getSignal(symbol: string, period: AnalysisPeriod) {
    return getReport('signal', symbol, period)
  },

  getFundamental(symbol: string) {
    return getReport('fundamental', symbol)
  },

  getIntelligence(symbol: string, period: AnalysisPeriod) {
    return getReport('intelligence', symbol, period)
  },

  async getIndicators(
    symbol: string,
    period: AnalysisPeriod,
    limit = 200
  ) {

    const response = await api.get<HistoricalIndicators>(
      `/analysis/indicators/${encodeURIComponent(symbol)}`,
      {
        params: { period, limit },
        timeout: 90000,
      }
    )

    return response.data
  },

}
