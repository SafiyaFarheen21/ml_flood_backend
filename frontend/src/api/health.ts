import { createApiClient } from './client'

export interface HealthResponse {
  status: string
}

export const checkHealth = async (apiKey?: string): Promise<HealthResponse> => {
  const client = createApiClient(apiKey)
  const response = await client.get<HealthResponse>('/health')
  return response.data
}



