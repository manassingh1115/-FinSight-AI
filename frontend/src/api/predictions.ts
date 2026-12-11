
import api from './client'

export type Horizon = 1 | 5 | 10

export type PredictionTask =
  | 'classification'
  | 'regression'

export interface ReportAvailability {
  evaluation: boolean
  walk_forward: boolean
  backtest: boolean
  risk_analysis: boolean
  shap_classification: boolean
  shap_regression: boolean
}

export interface PredictionStatus {
  service: string
  status: string
  model_registry_available: boolean
  live_inference_verified: boolean
  horizons: Record<string, ReportAvailability>
}

export const predictionApi = {

  async getStatus() {
    const response = await api.get<PredictionStatus>(
      '/predictions/status'
    )
    return response.data
  },

  async getModels() {
    const response = await api.get(
      '/predictions/models'
    )
    return response.data
  },

  async getEvaluation(horizon: Horizon) {
    const response = await api.get(
      `/predictions/evaluation/${horizon}`
    )
    return response.data
  },

  async getWalkForward(horizon: Horizon) {
    const response = await api.get(
      `/predictions/walk-forward/${horizon}`
    )
    return response.data
  },

  async getBacktest(horizon: Horizon) {
    const response = await api.get(
      `/predictions/backtest/${horizon}`
    )
    return response.data
  },

  async getRisk(horizon: Horizon) {
    const response = await api.get(
      `/predictions/risk/${horizon}`
    )
    return response.data
  },

  async getExplanation(
    horizon: Horizon,
    task: PredictionTask = 'classification'
  ) {
    const response = await api.get(
      `/predictions/explain/${horizon}`,
      { params: { task } }
    )
    return response.data
  },

}
