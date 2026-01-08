import { createApiClient, getAdminKey } from './client'

export interface ModelMetadata {
  version?: string
  dataset_path?: string
  train_samples?: number
  val_samples?: number
  test_samples?: number
  depth_rmse_val?: number
  depth_rmse_test?: number
  flood_auc_val?: number
  flood_auc_test?: number
  feature_cols?: string[]
  target_reg?: string
  target_cls?: string
  created_at?: string
  random_state?: number
  metadata_file?: string
}

export const getModelVersion = async (apiKey?: string): Promise<ModelMetadata> => {
  const client = createApiClient(apiKey)
  const response = await client.get<ModelMetadata>('/model/version')
  return response.data
}

export const generateDataset = async (force: boolean = false, apiKey?: string): Promise<{ status: string; message?: string }> => {
  const client = createApiClient(apiKey || getAdminKey())
  const response = await client.post<{ status: string; message?: string }>('/generate-dataset', null, {
    params: { force },
  })
  return response.data
}

export const trainModel = async (apiKey?: string): Promise<{ status: string; message?: string }> => {
  const client = createApiClient(apiKey || getAdminKey())
  const response = await client.post<{ status: string; message?: string }>('/train')
  return response.data
}



