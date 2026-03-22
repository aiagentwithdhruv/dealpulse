import { apiClient } from '../lib/api'
import { API_PATHS } from '../lib/constants'
import type {
  ApiResponse,
  ApiListResponse,
  Call,
  TranscriptChunk,
  CallAnalytics,
  Objection,
  Suggestion,
} from '../types'

type CallFilters = Record<string, string | number | boolean | undefined>

export const callsService = {
  list(filters?: CallFilters): Promise<ApiListResponse<Call>> {
    return apiClient.get(API_PATHS.CALLS.LIST, filters)
  },

  get(id: string): Promise<ApiResponse<Call>> {
    return apiClient.get(API_PATHS.CALLS.DETAIL(id))
  },

  create(data: {
    deal_id: string
    contact_id?: string
    call_type: string
    notes?: string
  }): Promise<ApiResponse<Call>> {
    return apiClient.post(API_PATHS.CALLS.LIST, data)
  },

  update(id: string, data: Partial<Call>): Promise<ApiResponse<Call>> {
    return apiClient.patch(API_PATHS.CALLS.DETAIL(id), data)
  },

  start(id: string): Promise<ApiResponse<Call>> {
    return apiClient.post(API_PATHS.CALLS.START(id))
  },

  end(id: string): Promise<ApiResponse<Call>> {
    return apiClient.post(API_PATHS.CALLS.END(id))
  },

  getTranscript(id: string, params?: CallFilters): Promise<ApiListResponse<TranscriptChunk>> {
    return apiClient.get(API_PATHS.CALLS.TRANSCRIPT(id), params)
  },

  getAnalytics(id: string): Promise<ApiResponse<CallAnalytics>> {
    return apiClient.get(API_PATHS.CALLS.ANALYTICS(id))
  },

  getObjections(id: string): Promise<ApiListResponse<Objection>> {
    return apiClient.get(API_PATHS.CALLS.OBJECTIONS(id))
  },

  getSuggestions(id: string): Promise<ApiListResponse<Suggestion>> {
    return apiClient.get(API_PATHS.CALLS.SUGGESTIONS(id))
  },

  getRecording(id: string): Promise<ApiResponse<{ url: string; expires_in: number }>> {
    return apiClient.get(API_PATHS.CALLS.RECORDING(id))
  },

  getActive(): Promise<ApiListResponse<Call>> {
    return apiClient.get(API_PATHS.CALLS.ACTIVE)
  },
}
