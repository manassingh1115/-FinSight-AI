
import api from './client'

export type Currency = 'INR' | 'USD'

export interface Portfolio {
  id: number
  name: string
  description: string | null
  currency: Currency
  holding_count: number
  created_at: string
  updated_at: string
}

export interface PortfolioCreate {
  name: string
  description?: string | null
  currency: Currency
}

export type PortfolioUpdate = Partial<PortfolioCreate>

export interface HoldingCreate {
  symbol: string
  quantity: number
  purchase_price: number
  purchase_date: string
}

export type HoldingUpdate = Partial<HoldingCreate>

export interface Holding extends HoldingCreate {
  id: number
  portfolio_id: number
  invested_amount: number
  created_at: string
  updated_at: string
}

export interface PortfolioDetails extends Portfolio {
  holdings: Holding[]
}

export interface ValuedHolding extends Holding {
  company_name?: string
  sector?: string
  current_price: number | null
  current_value: number | null
  profit_loss: number | null
  return_percent: number | null
  daily_change_percent: number | null
  allocation_percent: number | null
  price_date?: string
  price_type?: string
  status: 'available' | 'unavailable'
}

export interface PortfolioSummary {
  currency: Currency
  total_invested: number
  current_value: number | null
  total_profit_loss: number | null
  return_percent: number | null
  valued_investment: number
  valued_current_value: number
  valued_profit_loss: number
  valued_return_percent: number | null
  total_holdings: number
  valued_holdings: number
  unavailable_holdings: number
  profitable_holdings: number
  loss_making_holdings: number
}

export interface StockAllocation {
  symbol: string
  value: number
  allocation_percent: number
}

export interface SectorAllocation {
  sector: string
  value: number
  allocation_percent: number
}

export interface UnavailableHolding {
  symbol: string
  holding_id: number
  error: string
}

export interface PortfolioAnalytics {
  status: 'complete' | 'partial'
  portfolio: Portfolio
  summary: PortfolioSummary
  holdings: ValuedHolding[]
  stock_allocation: StockAllocation[]
  sector_allocation: SectorAllocation[]
  allocation_basis: string
  best_performer: ValuedHolding | null
  worst_performer: ValuedHolding | null
  unavailable: UnavailableHolding[]
  valuation_method: string
  return_method: string
  source: string
}

export const portfolioApi = {

  async getHealth() {
    const response = await api.get(
      '/portfolios/health'
    )

    return response.data
  },

  async getAll() {
    const response = await api.get<{
      total: number
      portfolios: Portfolio[]
    }>('/portfolios')

    return response.data
  },

  async getById(portfolioId: number) {
    const response = await api.get<PortfolioDetails>(
      `/portfolios/${portfolioId}`
    )

    return response.data
  },

  async create(payload: PortfolioCreate) {
    const response = await api.post<Portfolio>(
      '/portfolios',
      payload
    )

    return response.data
  },

  async update(
    portfolioId: number,
    payload: PortfolioUpdate
  ) {
    const response = await api.patch<Portfolio>(
      `/portfolios/${portfolioId}`,
      payload
    )

    return response.data
  },

  async remove(portfolioId: number) {
    const response = await api.delete(
      `/portfolios/${portfolioId}`
    )

    return response.data
  },

  async getHoldings(portfolioId: number) {
    const response = await api.get<{
      portfolio_id: number
      currency: Currency
      total: number
      holdings: Holding[]
    }>(`/portfolios/${portfolioId}/holdings`)

    return response.data
  },

  async addHolding(
    portfolioId: number,
    payload: HoldingCreate
  ) {
    const response = await api.post<Holding>(
      `/portfolios/${portfolioId}/holdings`,
      payload
    )

    return response.data
  },

  async updateHolding(
    portfolioId: number,
    holdingId: number,
    payload: HoldingUpdate
  ) {
    const response = await api.patch<Holding>(
      `/portfolios/${portfolioId}/holdings/${holdingId}`,
      payload
    )

    return response.data
  },

  async removeHolding(
    portfolioId: number,
    holdingId: number
  ) {
    const response = await api.delete(
      `/portfolios/${portfolioId}/holdings/${holdingId}`
    )

    return response.data
  },

  async getAnalytics(portfolioId: number) {
    const response = await api.get<PortfolioAnalytics>(
      `/portfolios/${portfolioId}/analytics`
    )

    return response.data
  },

  async getAllocation(portfolioId: number) {
    const response = await api.get<{
      portfolio_id: number
      status: 'complete' | 'partial'
      currency: Currency
      stock_allocation: StockAllocation[]
      sector_allocation: SectorAllocation[]
      allocation_basis: string
      unavailable: UnavailableHolding[]
    }>(`/portfolios/${portfolioId}/allocation`)

    return response.data
  },

  async getPerformance(portfolioId: number) {
    const response = await api.get<{
      portfolio_id: number
      status: 'complete' | 'partial'
      summary: PortfolioSummary
      best_performer: ValuedHolding | null
      worst_performer: ValuedHolding | null
      valuation_method: string
      return_method: string
      unavailable: UnavailableHolding[]
    }>(`/portfolios/${portfolioId}/performance`)

    return response.data
  }
}
