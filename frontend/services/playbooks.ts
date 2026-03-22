import { apiClient } from '../lib/api'
import type { ApiResponse, ApiListResponse, Playbook, PlaybookStep } from '../types'

type Params = Record<string, string | number | boolean | undefined>

export const playbooksService = {
  list(params?: Params): Promise<ApiListResponse<Playbook>> {
    return apiClient.get('/playbooks', params)
  },

  get(id: string): Promise<ApiResponse<Playbook>> {
    return apiClient.get(`/playbooks/${id}`)
  },

  create(data: Partial<Playbook>): Promise<ApiResponse<Playbook>> {
    return apiClient.post('/playbooks', data)
  },

  update(id: string, data: Partial<Playbook>): Promise<ApiResponse<Playbook>> {
    return apiClient.patch(`/playbooks/${id}`, data)
  },

  getSteps(id: string): Promise<ApiListResponse<PlaybookStep>> {
    return apiClient.get(`/playbooks/${id}/steps`)
  },

  addStep(id: string, data: Partial<PlaybookStep>): Promise<ApiResponse<PlaybookStep>> {
    return apiClient.post(`/playbooks/${id}/steps`, data)
  },

  getEffectiveness(id: string): Promise<ApiResponse<Record<string, unknown>>> {
    return apiClient.get(`/playbooks/${id}/effectiveness`)
  },
}
