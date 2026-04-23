import axios from 'axios'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export interface BriefRequest {
  query: string
  thread_id: string
}

export interface BriefResponse {
  result: string
}

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

export const api = {
  async health() {
    const response = await apiClient.get('/health')
    return response.data
  },

  async createBrief(request: BriefRequest): Promise<BriefResponse> {
    const response = await apiClient.post('/brief', request)
    return response.data
  },
}
