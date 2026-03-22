import { apiClient } from '../lib/api'
import { API_PATHS } from '../lib/constants'
import type { ApiResponse, AuthTokens, User } from '../types'

export const authService = {
  login(email: string, password: string): Promise<ApiResponse<AuthTokens>> {
    return apiClient.post(API_PATHS.AUTH.LOGIN, { email, password })
  },

  signup(data: {
    email: string
    password: string
    display_name: string
    organization_name: string
  }): Promise<ApiResponse<AuthTokens>> {
    return apiClient.post(API_PATHS.AUTH.SIGNUP, data)
  },

  refresh(refreshToken: string): Promise<ApiResponse<{ access_token: string; refresh_token: string }>> {
    return apiClient.post(API_PATHS.AUTH.REFRESH, { refresh_token: refreshToken })
  },

  logout(): Promise<void> {
    return apiClient.post(API_PATHS.AUTH.LOGOUT)
  },

  me(): Promise<ApiResponse<User>> {
    return apiClient.get(API_PATHS.AUTH.ME)
  },

  updateMe(data: Partial<User>): Promise<ApiResponse<User>> {
    return apiClient.patch(API_PATHS.AUTH.ME, data)
  },

  invite(email: string, role: string, teamId?: string): Promise<ApiResponse<{ invite_id: string }>> {
    return apiClient.post(API_PATHS.AUTH.INVITE, { email, role, team_id: teamId })
  },

  acceptInvite(token: string): Promise<ApiResponse<AuthTokens>> {
    return apiClient.post('/auth/accept-invite', { token })
  },
}
