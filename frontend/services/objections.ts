import { apiClient } from '../lib/api'
import { API_PATHS } from '../lib/constants'
import type { ApiResponse, ApiListResponse, Objection, ObjectionType, ObjectionStats } from '../types'

type Filters = Record<string, string | number | boolean | undefined>

export const objectionsService = {
  list(filters?: Filters): Promise<ApiListResponse<Objection>> {
    return apiClient.get(API_PATHS.OBJECTIONS.LIST, filters)
  },

  getTypes(): Promise<ApiListResponse<ObjectionType>> {
    return apiClient.get(API_PATHS.OBJECTIONS.TYPES)
  },

  getStats(params?: Filters): Promise<ApiResponse<ObjectionStats>> {
    return apiClient.get(API_PATHS.OBJECTIONS.STATS, params)
  },
}
