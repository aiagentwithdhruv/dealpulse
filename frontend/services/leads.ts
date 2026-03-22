import { apiClient } from '../lib/api'
import { API_PATHS } from '../lib/constants'
import type { ApiResponse, ApiListResponse, Lead, LeadScore } from '../types'

type Params = Record<string, string | number | boolean | undefined>

export const leadsService = {
  list(params?: Params): Promise<ApiListResponse<Lead>> {
    return apiClient.get(API_PATHS.LEADS.LIST, params)
  },

  get(id: string): Promise<ApiResponse<Lead>> {
    return apiClient.get(API_PATHS.LEADS.DETAIL(id))
  },

  create(data: Partial<Lead>): Promise<ApiResponse<Lead>> {
    return apiClient.post(API_PATHS.LEADS.LIST, data)
  },

  update(id: string, data: Partial<Lead>): Promise<ApiResponse<Lead>> {
    return apiClient.patch(API_PATHS.LEADS.DETAIL(id), data)
  },

  getScore(id: string): Promise<ApiResponse<LeadScore>> {
    return apiClient.get(API_PATHS.LEADS.SCORE(id))
  },

  convert(id: string, dealData?: Record<string, unknown>): Promise<ApiResponse<{ deal_id: string }>> {
    return apiClient.post(API_PATHS.LEADS.CONVERT(id), dealData)
  },
}
