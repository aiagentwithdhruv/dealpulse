-- DealPulse: Create all enum types

CREATE TYPE user_role_enum AS ENUM ('admin', 'manager', 'rep', 'viewer');
CREATE TYPE deal_stage_enum AS ENUM (
  'prospecting', 'qualification', 'discovery', 'demo',
  'proposal', 'negotiation', 'closed_won', 'closed_lost'
);
CREATE TYPE call_status_enum AS ENUM ('created', 'active', 'completed', 'failed', 'cancelled');
CREATE TYPE call_type_enum AS ENUM ('outbound', 'inbound', 'scheduled');
CREATE TYPE speaker_enum AS ENUM ('rep', 'prospect', 'unknown');
CREATE TYPE lead_status_enum AS ENUM ('new', 'contacted', 'qualified', 'unqualified', 'converted', 'nurturing', 'lost');
CREATE TYPE objection_type_enum AS ENUM (
  'pricing', 'timing', 'authority', 'need', 'competition',
  'risk', 'status_quo', 'integration', 'custom'
);
CREATE TYPE coaching_type_enum AS ENUM ('objection_response', 'battlecard', 'talk_track', 'nudge', 'custom');
CREATE TYPE crm_provider_enum AS ENUM ('salesforce', 'hubspot', 'zoho');
CREATE TYPE sync_status_enum AS ENUM ('not_configured', 'pending', 'synced', 'failed', 'conflict');
CREATE TYPE priority_enum AS ENUM ('low', 'medium', 'high', 'critical');
CREATE TYPE notification_type_enum AS ENUM (
  'objection_alert', 'coaching_feedback', 'deal_at_risk',
  'deal_stalled', 'call_review', 'score_change', 'system'
);
CREATE TYPE playbook_type_enum AS ENUM (
  'discovery', 'demo', 'negotiation', 'closing',
  'objection_handling', 'competitive', 'custom'
);
