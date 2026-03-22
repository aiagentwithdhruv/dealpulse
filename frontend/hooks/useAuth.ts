'use client'

import { useState, useEffect, useCallback } from 'react'
import type { User, UserRole } from '../types'
import { authService } from '../services/auth'
import { apiClient } from '../lib/api'

interface AuthState {
  user: User | null
  isAuthenticated: boolean
  isLoading: boolean
  error: string | null
}

interface AuthActions {
  login: (email: string, password: string) => Promise<void>
  signup: (data: {
    email: string
    password: string
    display_name: string
    organization_name: string
  }) => Promise<void>
  logout: () => Promise<void>
  refreshUser: () => Promise<void>
  isAdmin: () => boolean
  isManager: () => boolean
  isRep: () => boolean
  hasRole: (roles: UserRole[]) => boolean
}

export function useAuth(): AuthState & AuthActions {
  const [state, setState] = useState<AuthState>({
    user: null,
    isAuthenticated: false,
    isLoading: true,
    error: null,
  })

  const setUser = (user: User | null) => {
    setState({
      user,
      isAuthenticated: user !== null,
      isLoading: false,
      error: null,
    })
  }

  const setError = (error: string) => {
    setState((prev) => ({ ...prev, error, isLoading: false }))
  }

  useEffect(() => {
    const token = apiClient.getToken()
    if (!token) {
      setState((prev) => ({ ...prev, isLoading: false }))
      return
    }
    authService
      .me()
      .then((res) => setUser(res.data))
      .catch(() => {
        apiClient.clearTokens()
        setState((prev) => ({ ...prev, isLoading: false }))
      })
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    setState((prev) => ({ ...prev, isLoading: true, error: null }))
    try {
      const res = await authService.login(email, password)
      const { access_token, refresh_token, user } = res.data
      apiClient.setTokens(access_token, refresh_token)
      setUser(user)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed')
      throw err
    }
  }, [])

  const signup = useCallback(
    async (data: {
      email: string
      password: string
      display_name: string
      organization_name: string
    }) => {
      setState((prev) => ({ ...prev, isLoading: true, error: null }))
      try {
        const res = await authService.signup(data)
        const { access_token, refresh_token, user } = res.data
        apiClient.setTokens(access_token, refresh_token)
        setUser(user)
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Signup failed')
        throw err
      }
    },
    [],
  )

  const logout = useCallback(async () => {
    try {
      await authService.logout()
    } finally {
      apiClient.clearTokens()
      setUser(null)
    }
  }, [])

  const refreshUser = useCallback(async () => {
    try {
      const res = await authService.me()
      setUser(res.data)
    } catch {
      apiClient.clearTokens()
      setUser(null)
    }
  }, [])

  const isAdmin = useCallback(() => state.user?.role === 'admin', [state.user])
  const isManager = useCallback(
    () => state.user?.role === 'manager' || state.user?.role === 'admin',
    [state.user],
  )
  const isRep = useCallback(
    () =>
      state.user?.role === 'rep' ||
      state.user?.role === 'manager' ||
      state.user?.role === 'admin',
    [state.user],
  )
  const hasRole = useCallback(
    (roles: UserRole[]) => (state.user ? roles.includes(state.user.role) : false),
    [state.user],
  )

  return {
    ...state,
    login,
    signup,
    logout,
    refreshUser,
    isAdmin,
    isManager,
    isRep,
    hasRole,
  }
}
