import { apiClient } from '../lib/api'
import { API_PATHS } from '../lib/constants'
import type { ApiResponse, ApiListResponse, User, Team, AIConfig, Organization } from '../types'

type Params = Record<string, string | number | boolean | undefined>

export const adminService = {
  getOrg(): Promise<ApiResponse<Organization>> {
    return apiClient.get(API_PATHS.ADMIN.ORGANIZATION)
  },

  updateOrg(data: Partial<Organization>): Promise<ApiResponse<Organization>> {
    return apiClient.patch(API_PATHS.ADMIN.ORGANIZATION, data)
  },

  listUsers(params?: Params): Promise<ApiListResponse<User>> {
    return apiClient.get(API_PATHS.ADMIN.USERS, params)
  },

  inviteUser(data: { email: string; role: string; team_id?: string }): Promise<ApiResponse<{ invite_id: string }>> {
    return apiClient.post(`${API_PATHS.ADMIN.USERS}/invite`, data)
  },

  updateUser(id: string, data: Partial<User>): Promise<ApiResponse<User>> {
    return apiClient.patch(API_PATHS.ADMIN.USER_DETAIL(id), data)
  },

  deactivateUser(id: string): Promise<void> {
    return apiClient.delete(API_PATHS.ADMIN.USER_DETAIL(id))
  },

  listTeams(params?: Params): Promise<ApiListResponse<Team>> {
    return apiClient.get(API_PATHS.ADMIN.TEAMS, params)
  },

  createTeam(data: { name: string; manager_id: string }): Promise<ApiResponse<Team>> {
    return apiClient.post(API_PATHS.ADMIN.TEAMS, data)
  },

  updateTeam(id: string, data: Partial<Team>): Promise<ApiResponse<Team>> {
    return apiClient.patch(API_PATHS.ADMIN.TEAM_DETAIL(id), data)
  },

  deleteTeam(id: string): Promise<void> {
    return apiClient.delete(API_PATHS.ADMIN.TEAM_DETAIL(id))
  },

  getAIConfig(): Promise<ApiResponse<AIConfig>> {
    return apiClient.get(API_PATHS.ADMIN.AI_CONFIG)
  },

  updateAIConfig(data: Partial<AIConfig>): Promise<ApiResponse<AIConfig>> {
    return apiClient.patch(API_PATHS.ADMIN.AI_CONFIG, data)
  },

  getUsage(params?: Params): Promise<ApiResponse<Record<string, unknown>>> {
    return apiClient.get(API_PATHS.ADMIN.USAGE, params)
  },
}
