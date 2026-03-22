import { apiClient } from '../lib/api'
import type { ApiResponse, ApiListResponse, Contact } from '../types'

type Params = Record<string, string | number | boolean | undefined>

export const contactsService = {
  list(params?: Params): Promise<ApiListResponse<Contact>> {
    return apiClient.get('/contacts', params)
  },

  get(id: string): Promise<ApiResponse<Contact>> {
    return apiClient.get(`/contacts/${id}`)
  },

  create(data: Partial<Contact>): Promise<ApiResponse<Contact>> {
    return apiClient.post('/contacts', data)
  },

  update(id: string, data: Partial<Contact>): Promise<ApiResponse<Contact>> {
    return apiClient.patch(`/contacts/${id}`, data)
  },

  getInteractions(id: string): Promise<ApiListResponse<Record<string, unknown>>> {
    return apiClient.get(`/contacts/${id}/interactions`)
  },
}
