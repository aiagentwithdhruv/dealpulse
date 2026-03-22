import { apiClient } from '../lib/api'
import type { ApiResponse, ApiListResponse, Recording, Bookmark } from '../types'

type Params = Record<string, string | number | boolean | undefined>

export const recordingsService = {
  list(params?: Params): Promise<ApiListResponse<Recording>> {
    return apiClient.get('/recordings', params)
  },

  get(id: string): Promise<ApiResponse<Recording>> {
    return apiClient.get(`/recordings/${id}`)
  },

  getPlayback(id: string): Promise<ApiResponse<{ url: string; expires_in: number }>> {
    return apiClient.get(`/recordings/${id}/playback`)
  },

  getBookmarks(id: string): Promise<ApiListResponse<Bookmark>> {
    return apiClient.get(`/recordings/${id}/bookmarks`)
  },

  addBookmark(
    id: string,
    data: { timestamp_seconds: number; note: string },
  ): Promise<ApiResponse<Bookmark>> {
    return apiClient.post(`/recordings/${id}/bookmarks`, data)
  },

  deleteBookmark(recordingId: string, bookmarkId: string): Promise<void> {
    return apiClient.delete(`/recordings/${recordingId}/bookmarks/${bookmarkId}`)
  },

  share(
    id: string,
    data: { expiry_hours?: number; permission?: string },
  ): Promise<ApiResponse<{ share_url: string }>> {
    return apiClient.post(`/recordings/${id}/share`, data)
  },

  search(query: string, params?: Params): Promise<ApiListResponse<Recording>> {
    return apiClient.get('/recordings/search', { q: query, ...params })
  },
}
