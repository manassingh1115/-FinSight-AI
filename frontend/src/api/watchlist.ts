
import api from './client'

export interface WatchlistCreate {
  name: string
  description?: string
}

export interface WatchlistUpdate {
  name?: string
  description?: string
}

export const watchlistApi = {

  async getAll() {
    const response = await api.get<unknown>(
      '/watchlists'
    )
    return response.data
  },

  async getById(id: number) {
    const response = await api.get<unknown>(
      `/watchlists/${id}`
    )
    return response.data
  },

  async create(payload: WatchlistCreate) {
    const response = await api.post(
      '/watchlists',
      payload
    )
    return response.data
  },

  async update(
    id: number,
    payload: WatchlistUpdate
  ) {
    const response = await api.patch(
      `/watchlists/${id}`,
      payload
    )
    return response.data
  },

  async remove(id: number) {
    const response = await api.delete(
      `/watchlists/${id}`
    )
    return response.data
  },

  async addStock(id: number, symbol: string) {
    const response = await api.post(
      `/watchlists/${id}/stocks`,
      {
        symbol: symbol.trim().toUpperCase(),
      }
    )
    return response.data
  },

  async removeStock(id: number, symbol: string) {
    const response = await api.delete(
      `/watchlists/${id}/stocks/${encodeURIComponent(symbol)}`
    )
    return response.data
  },

  async getPerformance(id: number) {
    const response = await api.get<unknown>(
      `/watchlists/${id}/performance`,
      {
        timeout: 60000,
      }
    )
    return response.data
  },

}
