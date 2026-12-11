
import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'

import { useQueryClient } from '@tanstack/react-query'

import {
  authApi,
  setSessionListener
} from '../api/auth'

import type {
  User,
  LoginPayload,
  RegisterPayload
} from '../api/auth'

import { AuthContext } from './useAuth'

export default function AuthProvider({
  children
}: {
  children: ReactNode
}) {

  const [user, setUser] =
    useState<User | null>(null)

  const [loading, setLoading] =
    useState(true)

  const queryClient = useQueryClient()

  useEffect(() => {

    let active = true

    setSessionListener(session => {

      if (active) {

        setUser(session?.user ?? null)

        if (!session) {

          queryClient.clear()
        }
      }
    })

    authApi.refresh()
      .then(session => {

        if (active) {
          setUser(session.user)
        }
      })
      .catch(() => {

        if (active) {
          setUser(null)
        }
      })
      .finally(() => {

        if (active) {
          setLoading(false)
        }
      })

    return () => {

      active = false

      setSessionListener(null)
    }

  }, [queryClient])

  async function login(payload: LoginPayload) {

    await queryClient.cancelQueries()

    queryClient.clear()

    const session = await authApi.login(payload)

    setUser(session.user)
  }

  async function register(payload: RegisterPayload) {

    await authApi.register(payload)

    await login({
      email: payload.email,
      password: payload.password
    })
  }

  async function logout() {

    await authApi.logout()

    await queryClient.cancelQueries()

    queryClient.clear()

    setUser(null)
  }

  return (

    <AuthContext.Provider
      value={{
        user,
        loading,
        login,
        register,
        logout
      }}
    >

      {children}

    </AuthContext.Provider>
  )
}
