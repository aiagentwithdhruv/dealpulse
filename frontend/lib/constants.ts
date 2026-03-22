import type { DealStage, ObjectionTypeKey } from '../types'

export const ROUTES = {
  LOGIN: '/login',
  SIGNUP: '/signup',
  DASHBOARD: '/dashboard',
  CALLS: '/dashboard/calls',
  CALL_DETAIL: (id: string) => `/dashboard/calls/${id}`,
  CALL_LIVE: (id: string) => `/dashboard/calls/${id}/live`,
  DEALS: '/dashboard/deals',
  DEAL_DETAIL: (id: string) => `/dashboard/deals/${id}`,
  ANALYTICS: '/dashboard/analytics',
  MANAGER: '/manager',
  MANAGER_TEAM: '/manager/team',
  MANAGER_PIPELINE: '/manager/pipeline',
  MANAGER_REVIEWS: '/manager/reviews',
  MANAGER_COACHING: '/manager/coaching',
  ADMIN: '/admin',
  ADMIN_USERS: '/admin/users',
  ADMIN_TEAMS: '/admin/teams',
  ADMIN_SETTINGS: '/admin/settings',
  ADMIN_CRM: '/admin/crm',
  ADMIN_USAGE: '/admin/usage',
} as const

export const API_PATHS = {
  AUTH: {
    LOGIN: '/auth/login',
    SIGNUP: '/auth/signup',
    REFRESH: '/auth/refresh',
    LOGOUT: '/auth/logout',
    ME: '/auth/me',
    INVITE: '/auth/invite',
  },
  CALLS: {
    LIST: '/calls',
    DETAIL: (id: string) => `/calls/${id}`,
    START: (id: string) => `/calls/${id}/start`,
    END: (id: string) => `/calls/${id}/end`,
    TRANSCRIPT: (id: string) => `/calls/${id}/transcript`,
    ANALYTICS: (id: string) => `/calls/${id}/analytics`,
    OBJECTIONS: (id: string) => `/calls/${id}/objections`,
    SUGGESTIONS: (id: string) => `/calls/${id}/suggestions`,
    RECORDING: (id: string) => `/calls/${id}/recording`,
    ACTIVE: '/calls/active',
  },
  DEALS: {
    LIST: '/deals',
    DETAIL: (id: string) => `/deals/${id}`,
    SCORE: (id: string) => `/deals/${id}/score`,
    SCORE_HISTORY: (id: string) => `/deals/${id}/score/history`,
    TIMELINE: (id: string) => `/deals/${id}/timeline`,
    CALLS: (id: string) => `/deals/${id}/calls`,
    PIPELINE: '/deals/pipeline',
    FORECAST: '/deals/forecast',
    AT_RISK: '/deals/at-risk',
  },
  OBJECTIONS: {
    LIST: '/objections',
    TYPES: '/objections/types',
    STATS: '/objections/stats',
  },
  SUGGESTIONS: {
    LIST: '/suggestions',
    FEEDBACK: (id: string) => `/suggestions/${id}/feedback`,
  },
  ANALYTICS: {
    DASHBOARD: '/analytics/dashboard',
    PIPELINE: '/analytics/pipeline',
    REPS: '/analytics/reps',
    REP_DETAIL: (id: string) => `/analytics/reps/${id}`,
    FORECAST: '/analytics/forecast',
    OBJECTIONS: '/analytics/objections',
  },
  ADMIN: {
    USERS: '/admin/users',
    USER_DETAIL: (id: string) => `/admin/users/${id}`,
    TEAMS: '/admin/teams',
    TEAM_DETAIL: (id: string) => `/admin/teams/${id}`,
    AI_CONFIG: '/admin/config/ai',
    USAGE: '/admin/usage',
    ORGANIZATION: '/admin/organization',
  },
  LEADS: {
    LIST: '/leads',
    DETAIL: (id: string) => `/leads/${id}`,
    SCORE: (id: string) => `/leads/${id}/score`,
    CONVERT: (id: string) => `/leads/${id}/convert`,
  },
  RECORDINGS: {
    LIST: '/recordings',
    DETAIL: (id: string) => `/recordings/${id}`,
    PLAYBACK: (id: string) => `/recordings/${id}/playback`,
    BOOKMARKS: (id: string) => `/recordings/${id}/bookmarks`,
  },
} as const

export const WS_BASE_URL = process.env.NEXT_PUBLIC_WS_URL ?? 'ws://localhost:8000'

export const WS_PATHS = {
  LIVE_CALL: (callId: string) => `${WS_BASE_URL}/api/v1/ws/calls/${callId}/live`,
  DASHBOARD: `${WS_BASE_URL}/api/v1/ws/dashboard`,
} as const

export const DEAL_STAGE_LABELS: Record<DealStage, string> = {
  prospecting: 'Prospecting',
  qualification: 'Qualification',
  discovery: 'Discovery',
  demo: 'Demo',
  proposal: 'Proposal',
  negotiation: 'Negotiation',
  closed_won: 'Closed Won',
  closed_lost: 'Closed Lost',
}

export const DEAL_STAGE_ORDER: DealStage[] = [
  'prospecting',
  'qualification',
  'discovery',
  'demo',
  'proposal',
  'negotiation',
  'closed_won',
  'closed_lost',
]

export const OBJECTION_TYPE_LABELS: Record<ObjectionTypeKey, string> = {
  pricing: 'Pricing',
  timing: 'Timing',
  competition: 'Competition',
  authority: 'Authority',
  need: 'Need',
  trust: 'Trust',
  complexity: 'Complexity',
}

export const OBJECTION_TYPE_COLORS: Record<ObjectionTypeKey, string> = {
  pricing: '#B91C1C',
  timing: '#B45309',
  competition: '#7C3AED',
  authority: '#0E7490',
  need: '#1D4ED8',
  trust: '#065F46',
  complexity: '#92400E',
}

export const SCORE_THRESHOLDS = {
  HIGH: 70,
  MEDIUM: 40,
} as const

export const PAGINATION_LIMIT = 20
