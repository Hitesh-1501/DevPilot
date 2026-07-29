import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

export const getUserRepositories = async () => {
  const { data } = await apiClient.get('/repositories')
  return data
}

export const getIssues = async (repoId: string) => {
  const { data } = await apiClient.get(`/repositories/${repoId}/issues`)
  return data
}

export const getEngineeredPlan = async (repoId: string) => {
  const { data } = await apiClient.get(`/repositories/${repoId}/engineering-plan`)
  return data
}
