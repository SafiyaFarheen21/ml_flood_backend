import { createApiClient } from './client'

export interface PointFeatures {
  features: number[]
}

export interface ExplainRequest {
  features?: number[]
  lat?: number
  lon?: number
}

export interface ExplainResponse {
  feature_names: string[]
  shap_values: number[]
  base_value: number
}

export interface PointPrediction {
  depth: number
  flood_probability: number
  risk_score?: number
}

export interface GridFeatures {
  points: number[][]
}

export interface GridPrediction {
  lat?: number | null
  lon?: number | null
  depth: number
  flood_probability: number
  risk_score: number
  risk_level?: string
  time_index?: number
  timestamp?: string
  rainfall_series?: number[]
  risk_series?: number[]
  is_water?: boolean
}

export interface GridPredictionsResponse {
  predictions: GridPrediction[]
  time_steps?: { index: number; label: string }[]
}

export const predictPoint = async (
  features: number[],
  apiKey?: string
): Promise<PointPrediction> => {
  const client = createApiClient(apiKey)
  const response = await client.post<PointPrediction>('/predict-point', {
    features,
  })
  return response.data
}

export const predictGrid = async (
  points: number[][],
  apiKey?: string
): Promise<GridPredictionsResponse> => {
  const client = createApiClient(apiKey)
  const response = await client.post<GridPredictionsResponse>('/predict-grid', {
    points,
  })
  return response.data
}

export const explainPoint = async (
  req: ExplainRequest,
  apiKey?: string
): Promise<ExplainResponse> => {
  const client = createApiClient(apiKey)
  const response = await client.post<ExplainResponse>('/explain-point', req)
  return response.data
}
