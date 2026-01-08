import { createApiClient } from './client'

export interface RealtimePrediction {
  lat: number
  lon: number
  flood_depth: number
  inundation_prob: number
  risk_score: number
  risk_level: string
  is_water: boolean
  forecasts?: {
    sarima: number
    lstm: number
  }
  current_features: Record<string, number>
}

export interface RealtimeResponse {
  predictions: RealtimePrediction[]
  rainfall_chart: {
    timestamps: string[]
    values: number[]
  }
}

export const getRealtimeRisk = async (
  lat: number,
  lon: number,
  apiKey?: string
): Promise<RealtimeResponse> => {
  const client = createApiClient(apiKey)
  const resp = await client.get<RealtimeResponse>('/predict-realtime', {
    params: { lat, lon },
  })
  return resp.data
}
