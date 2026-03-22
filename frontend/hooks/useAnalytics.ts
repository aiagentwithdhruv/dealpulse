'use client'

import { useState, useCallback } from 'react'
import type { DashboardData, RepPerformance, PipelineData } from '../types'
import { analyticsService } from '../services/analytics'

interface UseAnalyticsReturn {
  dashboard: DashboardData | null
  repPerformance: RepPerformance[]
  pipelineAnalytics: PipelineData | null
  isLoading: boolean
  error: string | null
  fetchDashboard: (period?: string) => Promise<void>
  fetchRepAnalytics: (repId?: string) => Promise<void>
  fetchPipelineAnalytics: (period?: string) => Promise<void>
}

export function useAnalytics(): UseAnalyticsReturn {
  const [dashboard, setDashboard] = useState<DashboardData | null>(null)
  const [repPerformance, setRepPerformance] = useState<RepPerformance[]>([])
  const [pipelineAnalytics, setPipelineAnalytics] = useState<PipelineData | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchDashboard = useCallback(async (period = '30d') => {
    setIsLoading(true)
    setError(null)
    try {
      const res = await analyticsService.dashboard({ period })
      setDashboard(res.data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard')
    } finally {
      setIsLoading(false)
    }
  }, [])

  const fetchRepAnalytics = useCallback(async (repId?: string) => {
    setIsLoading(true)
    setError(null)
    try {
      if (repId) {
        const res = await analyticsService.repDetail(repId)
        setRepPerformance([res.data])
      } else {
        const res = await analyticsService.reps()
        setRepPerformance(res.data)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load rep analytics')
    } finally {
      setIsLoading(false)
    }
  }, [])

  const fetchPipelineAnalytics = useCallback(async (period = '30d') => {
    setIsLoading(true)
    setError(null)
    try {
      const res = await analyticsService.pipeline({ period })
      setPipelineAnalytics(res.data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load pipeline analytics')
    } finally {
      setIsLoading(false)
    }
  }, [])

  return {
    dashboard,
    repPerformance,
    pipelineAnalytics,
    isLoading,
    error,
    fetchDashboard,
    fetchRepAnalytics,
    fetchPipelineAnalytics,
  }
}
