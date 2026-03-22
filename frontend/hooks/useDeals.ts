'use client'

import { useState, useCallback } from 'react'
import type { Deal, DealScore, PipelineData, ForecastData, ApiListResponse } from '../types'
import { dealsService } from '../services/deals'

interface UseDealsReturn {
  deals: Deal[]
  total: number
  isLoading: boolean
  error: string | null
  pipeline: PipelineData | null
  forecast: ForecastData | null
  fetchDeals: (filters?: Record<string, string | number | boolean | undefined>) => Promise<void>
  getDeal: (id: string) => Promise<Deal>
  createDeal: (data: Partial<Deal>) => Promise<Deal>
  updateDeal: (id: string, data: Partial<Deal>) => Promise<Deal>
  getDealScore: (id: string) => Promise<DealScore>
  fetchPipeline: () => Promise<void>
  fetchForecast: () => Promise<void>
}

export function useDeals(): UseDealsReturn {
  const [deals, setDeals] = useState<Deal[]>([])
  const [total, setTotal] = useState(0)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [pipeline, setPipeline] = useState<PipelineData | null>(null)
  const [forecast, setForecast] = useState<ForecastData | null>(null)

  const fetchDeals = useCallback(
    async (filters?: Record<string, string | number | boolean | undefined>) => {
      setIsLoading(true)
      setError(null)
      try {
        const res: ApiListResponse<Deal> = await dealsService.list(filters)
        setDeals(res.data)
        setTotal(res.total)
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load deals')
      } finally {
        setIsLoading(false)
      }
    },
    [],
  )

  const getDeal = useCallback(async (id: string): Promise<Deal> => {
    const res = await dealsService.get(id)
    return res.data
  }, [])

  const createDeal = useCallback(async (data: Partial<Deal>): Promise<Deal> => {
    const res = await dealsService.create(data)
    setDeals((prev) => [res.data, ...prev])
    return res.data
  }, [])

  const updateDeal = useCallback(async (id: string, data: Partial<Deal>): Promise<Deal> => {
    const res = await dealsService.update(id, data)
    setDeals((prev) => prev.map((d) => (d.id === id ? res.data : d)))
    return res.data
  }, [])

  const getDealScore = useCallback(async (id: string): Promise<DealScore> => {
    const res = await dealsService.getScore(id)
    return res.data
  }, [])

  const fetchPipeline = useCallback(async () => {
    try {
      const res = await dealsService.getPipeline()
      setPipeline(res.data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load pipeline')
    }
  }, [])

  const fetchForecast = useCallback(async () => {
    try {
      const res = await dealsService.getForecast()
      setForecast(res.data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load forecast')
    }
  }, [])

  return {
    deals,
    total,
    isLoading,
    error,
    pipeline,
    forecast,
    fetchDeals,
    getDeal,
    createDeal,
    updateDeal,
    getDealScore,
    fetchPipeline,
    fetchForecast,
  }
}
