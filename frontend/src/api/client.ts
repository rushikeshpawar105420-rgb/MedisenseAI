import axios from 'axios'

// Single shared axios instance for the whole app. Both `api/index.ts` (admin
// dashboard) and `services/doctorApi.ts` (doctor dashboard) import this
// instead of creating their own `axios.create(...)`, so the auth header and
// 401 handling live in exactly one place.
export const apiClient = axios.create({ baseURL: 'http://localhost:8000/api' })

// The current JWT, mirrored here from AuthContext via setAuthToken() so the
// interceptor can read it without importing React context into a plain
// module. AuthContext remains the single source of truth for the token;
// this is just a synced copy for the interceptor to attach to requests.
let currentToken: string | null = null

export function setAuthToken(token: string | null) {
  currentToken = token
}

// Also exposed so callers (e.g. the doctor WebSocket, which can't use axios
// interceptors) can read the token to build a `?token=` query param.
export function getAuthToken(): string | null {
  return currentToken
}

apiClient.interceptors.request.use((config) => {
  if (currentToken) {
    config.headers = config.headers ?? {}
    config.headers.Authorization = `Bearer ${currentToken}`
  }
  return config
})

// Registered by AuthContext; called whenever the API returns 401 so the app
// can drop the user back to /login with a message instead of failing silently.
let unauthorizedHandler: (() => void) | null = null

export function setUnauthorizedHandler(handler: () => void) {
  unauthorizedHandler = handler
}

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error?.response?.status === 401 && unauthorizedHandler) {
      unauthorizedHandler()
    }
    return Promise.reject(error)
  }
)

// ── Auth endpoints ───────────────────────────────────────────────────────
export const authApi = {
  login: (email: string, password: string) =>
    apiClient.post('/auth/login', { email, password }).then((r) => r.data),
  me: () => apiClient.get('/auth/me').then((r) => r.data),
}
