import { apiClient } from '../lib/api'
import { API_PATHS } from '../lib/constants'
import type {
  ApiResponse,
  ApiListResponse,
  Deal,
  DealScore,
  DealScoreHistory,
  DealTimelineEvent,
  PipelineData,
  ForecastData,
  Call,
} from '../types'

type Filters = Record<string, string | number | boolean | undefined>

export const dealsService = {
  list(filters?: Filters): Promise<ApiListResponse<Deal>> {
    return apiClient.get(API_PATHS.DEALS.LIST, filters)
  },

  get(id: string): Promise<ApiResponse<Deal>> {
    return apiClient.get(API_PATHS.DEALS.DETAIL(id))
  },

  create(data: Partial<Deal>): Promise<ApiResponse<Deal>> {
    return apiClient.post(API_PATHS.DEALS.LIST, data)
  },

  update(id: string, data: Partial<Deal>): Promise<ApiResponse<Deal>> {
    return apiClient.patch(API_PATHS.DEALS.DETAIL(id), data)
  },

  getScore(id: string): Promise<ApiResponse<DealScore>> {
    return apiClient.get(API_PATHS.DEALS.SCORE(id))
  },

  getScoreHistory(id: string): Promise<ApiListResponse<DealScoreHistory>> {
    return apiClient.get(API_PATHS.DEALS.SCORE_HISTORY(id))
  },

  refreshScore(id: string): Promise<ApiResponse<DealScore>> {
    return apiClient.post(`${API_PATHS.DEALS.DETAIL(id)}/score/refresh`)
  },

  getTimeline(id: string): Promise<ApiListResponse<DealTimelineEvent>> {
    return apiClient.get(API_PATHS.DEALS.TIMELINE(id))
  },

  getCalls(id: string): Promise<ApiListResponse<Call>> {
    return apiClient.get(API_PATHS.DEALS.CALLS(id))
  },

  getPipeline(): Promise<ApiResponse<PipelineData>> {
    return apiClient.get(API_PATHS.DEALS.PIPELINE)
  },

  getForecast(): Promise<ApiResponse<ForecastData>> {
    return apiClient.get(API_PATHS.DEALS.FORECAST)
  },

  getAtRisk(params?: Filters): Promise<ApiListResponse<Deal>> {
    return apiClient.get(API_PATHS.DEALS.AT_RISK, params)
  },
}
