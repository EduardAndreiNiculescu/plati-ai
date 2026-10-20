import axios from 'axios'
import { useAuthStore } from '@/stores/auth-store'

// URL-ul backend-ului FastAPI (Plăți AI) — rulează local pe portul 8000 by default.
export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
})

// Atașează JWT-ul (dacă userul e logat) — momentan rutele existente nu-l cer încă
// (vezi services/auth.py), dar rutele noi de auth/billing/cash-ledger îl acceptă.
apiClient.interceptors.request.use((config) => {
  const token = useAuthStore.getState().auth.accessToken
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})
