import { apiClient } from '../lib/api'
import { API_PATHS } from '../lib/constants'
import type { ApiResponse, ApiListResponse, DashboardData, RepPerformance, PipelineData, ForecastData } from '../types'

type Params = Record<string, string | number | boolean | undefined>

export const analyticsService = {
  dashboard(params?: Params): Promise<ApiResponse<DashboardData>> {
    return apiClient.get(API_PATHS.ANALYTICS.DASHBOARD, params)
  },

  pipeline(params?: Params): Promise<ApiResponse<PipelineData>> {
    return apiClient.get(API_PATHS.ANALYTICS.PIPELINE, params)
  },

  reps(params?: Params): Promise<ApiListResponse<RepPerformance>> {
    return apiClient.get(API_PATHS.ANALYTICS.REPS, params)
  },

  repDetail(id: string, params?: Params): Promise<ApiResponse<RepPerformance>> {
    return apiClient.get(API_PATHS.ANALYTICS.REP_DETAIL(id), params)
  },

  forecast(params?: Params): Promise<ApiResponse<ForecastData>> {
    return apiClient.get(API_PATHS.ANALYTICS.FORECAST, params)
  },

  objections(params?: Params): Promise<ApiResponse<Record<string, unknown>>> {
    return apiClient.get(API_PATHS.ANALYTICS.OBJECTIONS, params)
  },
}
