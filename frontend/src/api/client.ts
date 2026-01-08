import axios, { AxiosInstance, AxiosError } from 'axios'
import toast from 'react-hot-toast'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8080'

export const createApiClient = (apiKey?: string): AxiosInstance => {
  const client = axios.create({
    baseURL: API_URL,
    headers: {
      'Content-Type': 'application/json',
      'X-API-KEY': apiKey || import.meta.env.VITE_API_KEY || 'dev-test-key',
    },
  })

  client.interceptors.response.use(
    (response) => response,
    (error: AxiosError) => {
      if (error.response) {
        const message = (error.response.data as any)?.detail || error.message
        toast.error(`API Error: ${message}`)
      } else if (error.request) {
        toast.error('Network error: Could not reach server')
      } else {
        toast.error(`Error: ${error.message}`)
      }
      return Promise.reject(error)
    }
  )

  return client
}

export const getApiKey = (): string => {
  return import.meta.env.VITE_API_KEY || 'dev-test-key'
}

export const getAdminKey = (): string => {
  return import.meta.env.VITE_ADMIN_KEY || import.meta.env.VITE_API_KEY || 'dev-admin-key'
}



