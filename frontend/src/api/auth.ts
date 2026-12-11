
import axios from 'axios'
import api from './client'

export interface User {
  id: number
  full_name: string
  email: string
  is_active: boolean
  created_at: string
  last_login: string | null
}

export interface Session {
  access_token: string
  token_type: string
  expires_in: number
  user: User
}

export interface LoginPayload {
  email: string
  password: string
}

export interface RegisterPayload {
  full_name: string
  email: string
  password: string
}

const authClient = axios.create({
  baseURL: '/api',
  withCredentials: true,
  timeout: 15000
})

let accessToken: string | null = null

let refreshPromise: Promise<Session> | null = null

let sessionListener:
  ((session: Session | null) => void) | null = null

let generation = 0

export function setSessionListener(
  listener: ((session: Session | null) => void) | null
) {
  sessionListener = listener
}

function applySession(session: Session | null) {

  accessToken = session?.access_token ?? null

  sessionListener?.(session)
}

export function refreshSession(): Promise<Session> {

  if (refreshPromise) {
    return refreshPromise
  }

  const currentGeneration = generation

  refreshPromise = authClient
    .post<Session>('/auth/refresh')
    .then(response => {

      if (currentGeneration !== generation) {
        throw new Error('Session changed.')
      }

      applySession(response.data)

      return response.data
    })
    .catch(error => {

      if (currentGeneration === generation) {
        applySession(null)
      }

      throw error
    })
    .finally(() => {
      refreshPromise = null
    })

  return refreshPromise
}

api.interceptors.request.use(config => {

  if (accessToken) {

    config.headers.set(
      'Authorization',
      `Bearer ${accessToken}`
    )
  }

  return config
})

api.interceptors.response.use(

  response => response,

  async error => {

    const original = error.config

    if (
      error.response?.status !== 401 ||
      !original ||
      original._retried ||
      !accessToken
    ) {
      return Promise.reject(error)
    }

    original._retried = true

    try {

      const sentToken =
        original.headers?.Authorization

      if (sentToken !== `Bearer ${accessToken}`) {

        original.headers.Authorization =
          `Bearer ${accessToken}`

        return api(original)
      }

      const session = await refreshSession()

      original.headers.Authorization =
        `Bearer ${session.access_token}`

      return api(original)

    } catch {

      return Promise.reject(error)
    }
  }
)

export const authApi = {

  async register(payload: RegisterPayload) {

    const response = await authClient.post<User>(
      '/auth/register',
      payload
    )

    return response.data
  },

  async login(payload: LoginPayload) {

    if (refreshPromise) {
      await refreshPromise.catch(() => undefined)
    }

    generation += 1

    const response = await authClient.post<Session>(
      '/auth/login',
      payload
    )

    applySession(response.data)

    return response.data
  },

  refresh: refreshSession,

  async logout() {

    generation += 1

    if (refreshPromise) {
      await refreshPromise.catch(() => undefined)
    }

    await authClient.post('/auth/logout')

    applySession(null)
  }
}

export function getAuthError(error: unknown): string {

  if (axios.isAxiosError(error)) {

    const detail = error.response?.data?.detail

    if (typeof detail === 'string') {
      return detail
    }

    if (Array.isArray(detail)) {
      return 'Please check the information you entered.'
    }

    if (!error.response) {
      return 'Unable to connect to the backend.'
    }
  }

  return 'Something went wrong. Please try again.'
}
