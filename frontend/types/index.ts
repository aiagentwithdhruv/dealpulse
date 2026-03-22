// ─── Enums ────────────────────────────────────────────────────────────────────

export type UserRole = 'admin' | 'manager' | 'rep' | 'viewer'

export type DealStage =
  | 'prospecting'
  | 'qualification'
  | 'discovery'
  | 'demo'
  | 'proposal'
  | 'negotiation'
  | 'closed_won'
  | 'closed_lost'

export type CallType = 'outbound' | 'inbound' | 'demo' | 'follow_up' | 'discovery'

export type CallStatus = 'created' | 'active' | 'ended' | 'failed' | 'processing'

export type Speaker = 'rep' | 'prospect' | 'unknown'

export type LeadStatus =
  | 'new'
  | 'contacted'
  | 'qualified'
  | 'unqualified'
  | 'converted'
  | 'nurturing'
  | 'lost'

export type PlaybookType =
  | 'discovery'
  | 'demo'
  | 'negotiation'
  | 'closing'
  | 'objection_handling'
  | 'competitive'
  | 'custom'

export type CrmProvider = 'salesforce' | 'hubspot' | 'zoho'

export type ObjectionTypeKey =
  | 'pricing'
  | 'timing'
  | 'competition'
  | 'authority'
  | 'need'
  | 'trust'
  | 'complexity'

export type ScoreTrend = 'improving' | 'declining' | 'stable'

// ─── Auth & Users ─────────────────────────────────────────────────────────────

export interface User {
  id: string
  email: string
  display_name: string
  role: UserRole
  organization_id: string
  organization_name: string
  avatar_url?: string
  team_id?: string
  notification_preferences?: NotificationPreferences
  created_at: string
  last_active_at?: string
}

export interface NotificationPreferences {
  email_on_call_end: boolean
  email_on_at_risk_deal: boolean
  in_app_objection_alert: boolean
}

export interface Organization {
  id: string
  name: string
  plan: 'starter' | 'growth' | 'enterprise'
  recording_retention_days: number
  max_users: number
  max_calls_per_month: number
  created_at: string
}

export interface Team {
  id: string
  name: string
  organization_id: string
  manager_id: string
  manager_name?: string
  member_count: number
  created_at: string
}

export interface AuthTokens {
  access_token: string
  refresh_token: string
  expires_in: number
  user: User
}

// ─── Calls ────────────────────────────────────────────────────────────────────

export interface Call {
  id: string
  deal_id: string
  deal_name?: string
  rep_id: string
  rep_name?: string
  contact_id?: string
  contact_name?: string
  call_type: CallType
  status: CallStatus
  ws_url?: string
  notes?: string
  disposition?: string
  duration_seconds?: number
  recording_url?: string
  deal_score?: number
  objection_count?: number
  created_at: string
  started_at?: string
  ended_at?: string
}

export interface TranscriptChunk {
  id?: string
  call_id: string
  text: string
  speaker: Speaker
  timestamp_start: number
  timestamp_end: number
  is_final: boolean
  confidence: number
  sequence?: number
}

export interface KeyMoment {
  timestamp: number
  type: 'objection' | 'commitment' | 'question' | 'positive_signal'
  text: string
  resolution?: string
}

export interface ActionItem {
  text: string
  owner: 'rep' | 'prospect' | 'both'
}

export interface CallMetrics {
  talk_to_listen_ratio: number
  filler_word_count: number
  questions_asked_by_rep: number
  questions_asked_by_prospect: number
  duration_seconds: number
}

export interface CallAnalytics {
  call_id: string
  summary: string
  key_moments: KeyMoment[]
  action_items: ActionItem[]
  metrics: CallMetrics
  deal_score: number
  deal_score_change: number
  model_used: string
  generated_at: string
}

// ─── Deal Scoring ─────────────────────────────────────────────────────────────

export interface ScoreFactor {
  score: number
  weight: number
  signals: string[]
}

export interface DealScoreFactors {
  engagement_level: ScoreFactor
  objection_handling: ScoreFactor
  next_steps_commitment: ScoreFactor
  stakeholder_involvement: ScoreFactor
  recency: ScoreFactor
  stage_progression: ScoreFactor
}

export interface DealScore {
  deal_id: string
  current_score: number
  previous_score: number
  trend: ScoreTrend
  factors: DealScoreFactors
  risk_factors: string[]
  model_version: string
  last_updated_at: string
}

export interface DealScoreHistory {
  score: number
  recorded_at: string
  call_id?: string
}

// ─── Deals ────────────────────────────────────────────────────────────────────

export interface Deal {
  id: string
  title: string
  company_name: string
  contact_id?: string
  contact_name?: string
  owner_id: string
  owner_name?: string
  organization_id: string
  value: number
  currency: string
  stage: DealStage
  expected_close_date?: string
  current_score?: number
  score_trend?: ScoreTrend
  call_count?: number
  last_call_at?: string
  crm_external_id?: string
  notes?: string
  created_at: string
  updated_at: string
}

export interface DealTimelineEvent {
  id: string
  type: 'call' | 'score_change' | 'stage_change' | 'crm_sync' | 'note'
  timestamp: string
  title: string
  description?: string
  metadata?: Record<string, unknown>
}

// ─── Objections ───────────────────────────────────────────────────────────────

export interface ObjectionType {
  key: ObjectionTypeKey
  label: string
  description: string
  color: string
}

export interface Objection {
  id: string
  call_id: string
  deal_id?: string
  type: ObjectionTypeKey
  text: string
  confidence: number
  timestamp: number
  resolved?: boolean
  resolution_text?: string
  created_at: string
}

export interface ObjectionStats {
  total_objections: number
  resolution_rate: number
  by_type: Record<ObjectionTypeKey, { count: number; resolution_rate: number }>
  most_common: ObjectionTypeKey
  trend: 'improving' | 'worsening' | 'stable'
}

// ─── Suggestions ──────────────────────────────────────────────────────────────

export interface PlaybookReference {
  playbook_id: string
  step_title: string
}

export interface Suggestion {
  id: string
  call_id: string
  objection_id?: string
  objection_type: ObjectionTypeKey
  suggested_response: string
  playbook_reference?: PlaybookReference
  confidence: number
  model: string
  cost_usd?: number
  latency_ms?: number
  feedback?: SuggestionFeedback
  created_at: string
}

export interface SuggestionFeedback {
  accepted: boolean
  rating?: number
  submitted_at: string
}

// ─── Leads ────────────────────────────────────────────────────────────────────

export interface LeadScoreFactor {
  score: number
  weight: number
  signals: string[]
}

export interface LeadScoreFactors {
  icp_match: LeadScoreFactor
  engagement: LeadScoreFactor
  intent: LeadScoreFactor
  recency: LeadScoreFactor
}

export interface LeadScore {
  lead_id: string
  score: number
  factors: LeadScoreFactors
  is_hot: boolean
  decay_applied: boolean
  last_updated_at: string
}

export interface Lead {
  id: string
  name: string
  email?: string
  phone?: string
  company?: string
  title?: string
  source?: string
  status: LeadStatus
  owner_id: string
  owner_name?: string
  organization_id: string
  score?: number
  is_hot?: boolean
  notes?: string
  created_at: string
  updated_at: string
}

// ─── Contacts ─────────────────────────────────────────────────────────────────

export interface Contact {
  id: string
  name: string
  email?: string
  phone?: string
  company?: string
  title?: string
  organization_id: string
  deal_count?: number
  call_count?: number
  created_at: string
  updated_at: string
}

// ─── Playbooks ────────────────────────────────────────────────────────────────

export interface PlaybookStep {
  id: string
  playbook_id: string
  title: string
  content: string
  objection_responses?: Record<string, string>
  order: number
  created_at: string
}

export interface Playbook {
  id: string
  title: string
  type: PlaybookType
  stages: DealStage[]
  description?: string
  is_active: boolean
  organization_id: string
  step_count?: number
  effectiveness?: {
    win_rate_with_playbook: number
    avg_score_impact: number
  }
  created_at: string
  updated_at: string
}

// ─── Recordings ───────────────────────────────────────────────────────────────

export interface Recording {
  id: string
  call_id: string
  deal_name?: string
  rep_name?: string
  duration_seconds: number
  file_size_bytes?: number
  s3_key?: string
  playback_url?: string
  created_at: string
}

export interface Bookmark {
  id: string
  recording_id: string
  timestamp_seconds: number
  note: string
  created_by: string
  created_at: string
}

// ─── Analytics ────────────────────────────────────────────────────────────────

export interface PipelineStageData {
  stage: DealStage
  deal_count: number
  total_value: number
  avg_score: number
}

export interface PipelineData {
  total_deals: number
  total_value: number
  weighted_value: number
  deals_by_stage: Record<DealStage, number>
  at_risk_count: number
  stalled_count: number
  stages: PipelineStageData[]
}

export interface ForecastData {
  expected_revenue: number
  best_case: number
  worst_case: number
  confidence: number
  period: string
}

export interface RepPerformance {
  rep_id: string
  rep_name: string
  avatar_url?: string
  team_name?: string
  calls_made: number
  win_rate: number
  avg_deal_size: number
  avg_deal_score: number
  objection_resolution_rate: number
  pipeline_value: number
  period: string
}

export interface DashboardData {
  period: string
  pipeline: {
    total_deals: number
    total_value: number
    weighted_value: number
    deals_by_stage: Record<string, number>
    at_risk_count: number
    stalled_count: number
  }
  calls: {
    total_calls: number
    avg_duration_minutes: number
    avg_objections_per_call: number
    coaching_suggestions_delivered: number
    suggestion_acceptance_rate: number
  }
  scores: {
    avg_deal_score: number
    score_improving_count: number
    score_declining_count: number
    median_score: number
  }
  forecast: ForecastData
  performance: {
    win_rate: number
    avg_deal_cycle_days: number
    objection_resolution_rate: number
  }
}

// ─── Notifications ────────────────────────────────────────────────────────────

export interface Notification {
  id: string
  user_id: string
  type: 'at_risk_deal' | 'call_ended' | 'score_changed' | 'system' | 'invite'
  title: string
  message: string
  read: boolean
  action_url?: string
  created_at: string
}

// ─── CRM ──────────────────────────────────────────────────────────────────────

export interface CrmConnection {
  id: string
  organization_id: string
  provider: CrmProvider
  is_active: boolean
  auto_sync: boolean
  sync_on_call_end: boolean
  field_mapping: Record<string, string>
  last_sync_at?: string
  created_at: string
}

export interface CrmSyncLog {
  id: string
  connection_id: string
  status: 'success' | 'partial' | 'failed'
  records_synced: number
  records_failed: number
  error_message?: string
  started_at: string
  completed_at: string
}

// ─── AI Config ────────────────────────────────────────────────────────────────

export interface AIConfig {
  objection_detection: {
    enabled: boolean
    model: string
    confidence_threshold: number
    batch_interval_seconds: number
  }
  coaching_suggestions: {
    enabled: boolean
    model: string
    max_suggestions_per_call: number
    cache_ttl_seconds: number
  }
  deal_scoring: {
    enabled: boolean
    method: string
    weights: Record<string, number>
    at_risk_threshold: number
    stale_days_threshold: number
  }
  lead_scoring: {
    enabled: boolean
    decay_points_per_week: number
    hot_lead_threshold: number
  }
  post_call_summary: {
    enabled: boolean
    model: string
    include_action_items: boolean
    include_key_moments: boolean
  }
}

// ─── API Response Envelope ────────────────────────────────────────────────────

export interface ApiResponse<T> {
  data: T
  message?: string
}

export interface ApiListResponse<T> {
  data: T[]
  total: number
  next_cursor?: string
  has_more: boolean
}

export interface ApiError {
  code: string
  message: string
  details?: Record<string, unknown>
}

// ─── WebSocket Events ─────────────────────────────────────────────────────────

export interface WsTranscriptChunk {
  type: 'transcript_chunk'
  text: string
  speaker: Speaker
  timestamp_start: number
  timestamp_end: number
  is_final: boolean
  confidence: number
}

export interface WsObjectionDetected {
  type: 'objection_detected'
  objection_id: string
  objection_type: ObjectionTypeKey
  confidence: number
  text: string
  timestamp: number
}

export interface WsCoachingSuggestion {
  type: 'coaching_suggestion'
  suggestion_id: string
  objection_type: ObjectionTypeKey
  response: string
  playbook_ref?: { id: string; step: string }
}

export interface WsDealScoreUpdate {
  type: 'deal_score_update'
  deal_id: string
  score: number
  previous_score: number
  trend: ScoreTrend
  factors: DealScoreFactors
}

export interface WsCallMetric {
  type: 'call_metric'
  metric: string
  value: number
  timestamp: number
}

export interface WsCallEnded {
  type: 'call_ended'
  call_id: string
  duration_seconds: number
  final_score: number
}

export interface WsError {
  type: 'error'
  code: string
  message: string
}

export type WsServerEvent =
  | WsTranscriptChunk
  | WsObjectionDetected
  | WsCoachingSuggestion
  | WsDealScoreUpdate
  | WsCallMetric
  | WsCallEnded
  | WsError

export type WsConnectionStatus = 'connecting' | 'connected' | 'disconnected' | 'error'
