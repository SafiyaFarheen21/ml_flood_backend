import { createApiClient } from './client'

export interface UploadResponse {
  path: string
  filename: string
}

export interface PredictUploadRequest {
  path: string
}

export interface PredictUploadResponse {
  path: string
  num_predictions: number
}

export const uploadDataset = async (
  file: File,
  apiKey?: string,
  onProgress?: (progress: number) => void
): Promise<UploadResponse> => {
  const client = createApiClient(apiKey)
  const formData = new FormData()
  formData.append('file', file)

  const response = await client.post<UploadResponse>('/upload-dataset', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    onUploadProgress: (progressEvent) => {
      if (onProgress && progressEvent.total) {
        const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total)
        onProgress(progress)
      }
    },
  })
  return response.data
}

export const predictUpload = async (
  filePath: string,
  apiKey?: string
): Promise<PredictUploadResponse> => {
  const client = createApiClient(apiKey)
  const response = await client.post<PredictUploadResponse>('/predict-upload', {
    path: filePath,
  })
  return response.data
}



