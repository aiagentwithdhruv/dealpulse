-- DealPulse Initial Schema Migration
-- Creates all core tables, enums, indexes, and RLS policies

-- ============================================================
-- ENUMS
-- ============================================================

CREATE TYPE user_role_enum AS ENUM ('admin', 'manager', 'rep', 'viewer');
CREATE TYPE deal_stage_enum AS ENUM ('prospecting', 'qualification', 'discovery', 'demo', 'proposal', 'negotiation', 'closed_won', 'closed_lost');
CREATE TYPE call_type_enum AS ENUM ('outbound', 'inbound', 'scheduled');
CREATE TYPE call_status_enum AS ENUM ('created', 'active', 'completed', 'failed', 'cancelled');
CREATE TYPE speaker_enum AS ENUM ('rep', 'prospect', 'unknown');
CREATE TYPE lead_status_enum AS ENUM ('new', 'contacted', 'qualified', 'unqualified', 'converted', 'nurturing', 'lost');
CREATE TYPE crm_provider_enum AS ENUM ('hubspot', 'salesforce', 'zoho');
CREATE TYPE crm_sync_status_enum AS ENUM ('not_configured', 'pending', 'synced', 'failed', 'conflict');
CREATE TYPE playbook_type_enum AS ENUM ('discovery', 'demo', 'negotiation', 'closing', 'objection_handling', 'competitive', 'custom');
CREATE TYPE notification_type_enum AS ENUM ('objection_alert', 'coaching_feedback', 'deal_at_risk', 'deal_stalled', 'call_review', 'score_change', 'system');

-- ============================================================
-- EXTENSIONS
-- ============================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";

-- ============================================================
-- CORE TABLES
-- ============================================================

-- Organizations (tenants)
CREATE TABLE tenants (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL,
    slug TEXT NOT NULL UNIQUE,
    plan TEXT NOT NULL DEFAULT 'starter',
    settings JSONB NOT NULL DEFAULT '{}',
    deepgram_api_key_encrypted TEXT,
    recording_retention_days INTEGER DEFAULT 365,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Users
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    auth_id UUID UNIQUE,
    email TEXT NOT NULL,
    display_name TEXT NOT NULL,
    role user_role_enum NOT NULL DEFAULT 'rep',
    team_id UUID,
    status TEXT NOT NULL DEFAULT 'active',
    avatar_url TEXT,
    notification_preferences JSONB NOT NULL DEFAULT '{"email": true, "in_app": true}',
    metadata JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ,
    UNIQUE(organization_id, email)
);

-- Teams
CREATE TABLE teams (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    manager_id UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Add FK for users.team_id after teams table exists
ALTER TABLE users ADD CONSTRAINT fk_users_team FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE SET NULL;

-- Contacts
CREATE TABLE contacts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    company TEXT,
    title TEXT,
    source TEXT,
    metadata JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ
);

-- Deals
CREATE TABLE deals (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    owner_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    contact_id UUID REFERENCES contacts(id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    company_name TEXT NOT NULL,
    stage deal_stage_enum NOT NULL DEFAULT 'discovery',
    value NUMERIC(14, 2),
    currency TEXT NOT NULL DEFAULT 'USD',
    current_score INTEGER NOT NULL DEFAULT 0,
    score_trend TEXT NOT NULL DEFAULT 'stable',
    expected_close_date DATE,
    next_steps TEXT,
    notes TEXT,
    crm_external_id TEXT,
    crm_sync_status crm_sync_status_enum NOT NULL DEFAULT 'not_configured',
    crm_last_synced_at TIMESTAMPTZ,
    total_calls INTEGER NOT NULL DEFAULT 0,
    last_call_at TIMESTAMPTZ,
    metadata JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    closed_at TIMESTAMPTZ,
    deleted_at TIMESTAMPTZ
);

-- Leads
CREATE TABLE leads (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    owner_id UUID REFERENCES users(id) ON DELETE SET NULL,
    contact_id UUID REFERENCES contacts(id) ON DELETE SET NULL,
    name TEXT NOT NULL,
    email TEXT,
    company TEXT,
    title TEXT,
    source TEXT,
    status lead_status_enum NOT NULL DEFAULT 'new',
    score INTEGER NOT NULL DEFAULT 0,
    score_factors JSONB NOT NULL DEFAULT '{}',
    is_hot BOOLEAN NOT NULL DEFAULT FALSE,
    converted_deal_id UUID REFERENCES deals(id) ON DELETE SET NULL,
    last_interaction_at TIMESTAMPTZ,
    metadata JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ
);

-- Calls
CREATE TABLE calls (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    deal_id UUID NOT NULL REFERENCES deals(id) ON DELETE CASCADE,
    rep_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    contact_id UUID REFERENCES contacts(id) ON DELETE SET NULL,
    call_type call_type_enum NOT NULL DEFAULT 'outbound',
    status call_status_enum NOT NULL DEFAULT 'created',
    started_at TIMESTAMPTZ,
    ended_at TIMESTAMPTZ,
    duration_seconds INTEGER,
    deal_score_start INTEGER,
    deal_score_end INTEGER,
    objections_count INTEGER NOT NULL DEFAULT 0,
    suggestions_accepted INTEGER NOT NULL DEFAULT 0,
    talk_to_listen_ratio FLOAT,
    notes TEXT,
    disposition TEXT,
    metadata JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Call Transcripts (chunked)
CREATE TABLE call_transcripts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    call_id UUID NOT NULL REFERENCES calls(id) ON DELETE CASCADE,
    speaker speaker_enum NOT NULL DEFAULT 'unknown',
    text TEXT NOT NULL,
    timestamp_start FLOAT NOT NULL,
    timestamp_end FLOAT,
    is_final BOOLEAN NOT NULL DEFAULT TRUE,
    confidence FLOAT,
    chunk_index INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Call Segments (for talk-to-listen analysis)
CREATE TABLE call_segments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    call_id UUID NOT NULL REFERENCES calls(id) ON DELETE CASCADE,
    speaker speaker_enum NOT NULL,
    start_time FLOAT NOT NULL,
    end_time FLOAT NOT NULL,
    duration_seconds FLOAT NOT NULL,
    word_count INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Recordings
CREATE TABLE recordings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    call_id UUID NOT NULL REFERENCES calls(id) ON DELETE CASCADE,
    s3_key TEXT NOT NULL,
    file_size_bytes BIGINT,
    duration_seconds INTEGER,
    format TEXT NOT NULL DEFAULT 'webm',
    status TEXT NOT NULL DEFAULT 'uploading',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Recording Bookmarks
CREATE TABLE recording_bookmarks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    recording_id UUID NOT NULL REFERENCES recordings(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    timestamp_seconds FLOAT NOT NULL,
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- AI / COACHING TABLES
-- ============================================================

-- Objection Types (taxonomy)
CREATE TABLE objection_types (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID REFERENCES tenants(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    slug TEXT NOT NULL,
    description TEXT,
    examples JSONB NOT NULL DEFAULT '[]',
    is_system BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Seed system objection types
INSERT INTO objection_types (name, slug, description, is_system) VALUES
    ('Pricing', 'pricing', 'Cost, budget, or pricing concerns', TRUE),
    ('Timing', 'timing', 'Not the right time, too early, need more time', TRUE),
    ('Authority', 'authority', 'Need to check with decision maker', TRUE),
    ('Need', 'need', 'Don''t see the need, already have solution', TRUE),
    ('Competition', 'competition', 'Using or evaluating a competitor', TRUE),
    ('Risk', 'risk', 'Implementation, reliability, or change concerns', TRUE),
    ('Status Quo', 'status_quo', 'Happy with current process, resistance to change', TRUE),
    ('Integration', 'integration', 'Technical integration or compatibility concerns', TRUE);

-- Objection Detections
CREATE TABLE objection_detections (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    call_id UUID NOT NULL REFERENCES calls(id) ON DELETE CASCADE,
    deal_id UUID NOT NULL REFERENCES deals(id) ON DELETE CASCADE,
    objection_type_id UUID NOT NULL REFERENCES objection_types(id) ON DELETE RESTRICT,
    text TEXT NOT NULL,
    confidence FLOAT NOT NULL,
    timestamp_seconds FLOAT NOT NULL,
    resolved BOOLEAN NOT NULL DEFAULT FALSE,
    resolution_text TEXT,
    model_used TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Coaching Suggestions
CREATE TABLE coaching_suggestions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    call_id UUID NOT NULL REFERENCES calls(id) ON DELETE CASCADE,
    objection_id UUID REFERENCES objection_detections(id) ON DELETE SET NULL,
    text TEXT NOT NULL,
    strategy TEXT,
    playbook_ref JSONB,
    accepted BOOLEAN,
    edited_text TEXT,
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    model_used TEXT NOT NULL,
    input_tokens INTEGER,
    output_tokens INTEGER,
    cost_usd FLOAT,
    latency_ms INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- SCORING TABLES
-- ============================================================

-- Deal Scores (historical)
CREATE TABLE deal_scores (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    deal_id UUID NOT NULL REFERENCES deals(id) ON DELETE CASCADE,
    call_id UUID REFERENCES calls(id) ON DELETE SET NULL,
    score INTEGER NOT NULL CHECK (score >= 0 AND score <= 100),
    previous_score INTEGER,
    factors JSONB NOT NULL DEFAULT '{}',
    risk_factors JSONB NOT NULL DEFAULT '[]',
    model_version TEXT NOT NULL DEFAULT 'heuristic_v1',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Deal History (stage changes)
CREATE TABLE deal_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    deal_id UUID NOT NULL REFERENCES deals(id) ON DELETE CASCADE,
    field_name TEXT NOT NULL,
    old_value TEXT,
    new_value TEXT,
    changed_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Lead Scores (historical)
CREATE TABLE lead_scores (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    lead_id UUID NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
    score INTEGER NOT NULL CHECK (score >= 0 AND score <= 100),
    previous_score INTEGER,
    factors JSONB NOT NULL DEFAULT '{}',
    model_version TEXT NOT NULL DEFAULT 'heuristic_v1',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- PLAYBOOKS
-- ============================================================

CREATE TABLE playbooks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    description TEXT,
    type playbook_type_enum NOT NULL DEFAULT 'custom',
    stages deal_stage_enum[] NOT NULL DEFAULT '{}',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    usage_count INTEGER NOT NULL DEFAULT 0,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ
);

CREATE TABLE playbook_steps (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    playbook_id UUID NOT NULL REFERENCES playbooks(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    content TEXT,
    objection_responses JSONB NOT NULL DEFAULT '{}',
    step_order INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- CONTACT INTERACTIONS
-- ============================================================

CREATE TABLE contact_interactions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    contact_id UUID NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
    interaction_type TEXT NOT NULL,
    reference_id UUID,
    reference_type TEXT,
    summary TEXT,
    metadata JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- ANALYTICS
-- ============================================================

CREATE TABLE call_analytics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    call_id UUID NOT NULL REFERENCES calls(id) ON DELETE CASCADE UNIQUE,
    summary TEXT NOT NULL,
    key_moments JSONB NOT NULL DEFAULT '[]',
    action_items JSONB NOT NULL DEFAULT '[]',
    objections_summary JSONB NOT NULL DEFAULT '{}',
    next_steps TEXT,
    deal_health TEXT,
    coaching_notes TEXT,
    talk_to_listen_ratio FLOAT,
    filler_word_count INTEGER,
    questions_by_rep INTEGER,
    questions_by_prospect INTEGER,
    model_used TEXT NOT NULL,
    input_tokens INTEGER,
    output_tokens INTEGER,
    cost_usd FLOAT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE analytics_snapshots (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    snapshot_type TEXT NOT NULL,
    period TEXT NOT NULL,
    data JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- CRM (Phase 2)
-- ============================================================

CREATE TABLE crm_connections (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE UNIQUE,
    provider crm_provider_enum NOT NULL,
    credentials_encrypted TEXT NOT NULL,
    base_url TEXT,
    field_mapping JSONB NOT NULL DEFAULT '{}',
    auto_sync BOOLEAN NOT NULL DEFAULT FALSE,
    sync_on_call_end BOOLEAN NOT NULL DEFAULT TRUE,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    last_tested_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE crm_sync_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    deal_id UUID REFERENCES deals(id) ON DELETE SET NULL,
    call_id UUID REFERENCES calls(id) ON DELETE SET NULL,
    provider crm_provider_enum NOT NULL,
    direction TEXT NOT NULL DEFAULT 'outbound',
    status TEXT NOT NULL DEFAULT 'pending',
    fields_synced JSONB,
    crm_external_id TEXT,
    error TEXT,
    synced_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- NOTIFICATIONS
-- ============================================================

CREATE TABLE notifications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type notification_type_enum NOT NULL,
    title TEXT NOT NULL,
    body TEXT,
    link TEXT,
    read BOOLEAN NOT NULL DEFAULT FALSE,
    metadata JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- AUDIT & COMPLIANCE
-- ============================================================

CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    actor_id UUID REFERENCES users(id) ON DELETE SET NULL,
    action TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    resource_id UUID,
    details JSONB,
    ip TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE ai_decision_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    call_id UUID REFERENCES calls(id) ON DELETE SET NULL,
    deal_id UUID REFERENCES deals(id) ON DELETE SET NULL,
    decision_type TEXT NOT NULL,
    model TEXT NOT NULL,
    input_tokens INTEGER,
    output_tokens INTEGER,
    decision JSONB NOT NULL,
    confidence FLOAT,
    cost_usd FLOAT,
    latency_ms INTEGER,
    success BOOLEAN NOT NULL DEFAULT TRUE,
    error TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    key_hash TEXT NOT NULL,
    scopes JSONB NOT NULL DEFAULT '["read"]',
    expires_at TIMESTAMPTZ,
    last_used_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- INDEXES
-- ============================================================

-- Users
CREATE INDEX idx_users_org ON users(organization_id);
CREATE INDEX idx_users_email ON users(organization_id, email);
CREATE INDEX idx_users_role ON users(organization_id, role);
CREATE INDEX idx_users_team ON users(team_id);

-- Teams
CREATE INDEX idx_teams_org ON teams(organization_id);

-- Contacts
CREATE INDEX idx_contacts_org ON contacts(organization_id);
CREATE INDEX idx_contacts_company ON contacts(organization_id, company);
CREATE INDEX idx_contacts_email ON contacts(organization_id, email);

-- Deals
CREATE INDEX idx_deals_org ON deals(organization_id);
CREATE INDEX idx_deals_owner ON deals(organization_id, owner_id);
CREATE INDEX idx_deals_stage ON deals(organization_id, stage);
CREATE INDEX idx_deals_score ON deals(organization_id, current_score);
CREATE INDEX idx_deals_close_date ON deals(organization_id, expected_close_date);
CREATE INDEX idx_deals_crm_ext ON deals(organization_id, crm_external_id);
CREATE INDEX idx_deals_created ON deals(organization_id, created_at);

-- Leads
CREATE INDEX idx_leads_org ON leads(organization_id);
CREATE INDEX idx_leads_status ON leads(organization_id, status);
CREATE INDEX idx_leads_owner ON leads(organization_id, owner_id);
CREATE INDEX idx_leads_score ON leads(organization_id, score);

-- Calls
CREATE INDEX idx_calls_org ON calls(organization_id);
CREATE INDEX idx_calls_deal ON calls(deal_id);
CREATE INDEX idx_calls_rep ON calls(organization_id, rep_id);
CREATE INDEX idx_calls_status ON calls(organization_id, status);
CREATE INDEX idx_calls_started ON calls(organization_id, started_at);

-- Transcripts
CREATE INDEX idx_transcripts_call ON call_transcripts(call_id, chunk_index);
CREATE INDEX idx_transcripts_org ON call_transcripts(organization_id);
CREATE INDEX idx_transcripts_time ON call_transcripts(call_id, timestamp_start);

-- Call Segments
CREATE INDEX idx_segments_call ON call_segments(call_id);

-- Recordings
CREATE INDEX idx_recordings_call ON recordings(call_id);
CREATE INDEX idx_recordings_org ON recordings(organization_id);

-- Objection Detections
CREATE INDEX idx_objections_call ON objection_detections(call_id);
CREATE INDEX idx_objections_deal ON objection_detections(deal_id);
CREATE INDEX idx_objections_org ON objection_detections(organization_id);
CREATE INDEX idx_objections_type ON objection_detections(objection_type_id);
CREATE INDEX idx_objections_conf ON objection_detections(confidence);

-- Coaching Suggestions
CREATE INDEX idx_suggestions_call ON coaching_suggestions(call_id);
CREATE INDEX idx_suggestions_org ON coaching_suggestions(organization_id);
CREATE INDEX idx_suggestions_accepted ON coaching_suggestions(accepted);

-- Deal Scores
CREATE INDEX idx_deal_scores_deal ON deal_scores(deal_id, created_at);
CREATE INDEX idx_deal_scores_org ON deal_scores(organization_id);

-- Deal History
CREATE INDEX idx_deal_history_deal ON deal_history(deal_id, created_at);

-- Lead Scores
CREATE INDEX idx_lead_scores_lead ON lead_scores(lead_id, created_at);

-- Playbooks
CREATE INDEX idx_playbooks_org ON playbooks(organization_id);
CREATE INDEX idx_playbooks_type ON playbooks(organization_id, type);
CREATE INDEX idx_playbook_steps_playbook ON playbook_steps(playbook_id, step_order);

-- Contact Interactions
CREATE INDEX idx_contact_interactions_contact ON contact_interactions(contact_id, created_at);

-- Call Analytics
CREATE INDEX idx_call_analytics_call ON call_analytics(call_id);

-- Analytics Snapshots
CREATE INDEX idx_analytics_snapshots_org ON analytics_snapshots(organization_id, snapshot_type, period);

-- CRM
CREATE INDEX idx_crm_sync_org ON crm_sync_logs(organization_id);
CREATE INDEX idx_crm_sync_deal ON crm_sync_logs(deal_id);
CREATE INDEX idx_crm_sync_status ON crm_sync_logs(status);

-- Notifications
CREATE INDEX idx_notifications_user ON notifications(user_id, read, created_at);
CREATE INDEX idx_notifications_org ON notifications(organization_id);

-- Audit Logs
CREATE INDEX idx_audit_org ON audit_logs(organization_id, created_at);
CREATE INDEX idx_audit_actor ON audit_logs(actor_id);
CREATE INDEX idx_audit_resource ON audit_logs(resource_type, resource_id);

-- AI Decision Logs
CREATE INDEX idx_ai_logs_org ON ai_decision_logs(organization_id, created_at);
CREATE INDEX idx_ai_logs_call ON ai_decision_logs(call_id);
CREATE INDEX idx_ai_logs_type ON ai_decision_logs(decision_type);

-- API Keys
CREATE INDEX idx_api_keys_org ON api_keys(organization_id);
CREATE INDEX idx_api_keys_hash ON api_keys(key_hash);

-- ============================================================
-- ROW LEVEL SECURITY
-- ============================================================

ALTER TABLE tenants ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE teams ENABLE ROW LEVEL SECURITY;
ALTER TABLE contacts ENABLE ROW LEVEL SECURITY;
ALTER TABLE deals ENABLE ROW LEVEL SECURITY;
ALTER TABLE leads ENABLE ROW LEVEL SECURITY;
ALTER TABLE calls ENABLE ROW LEVEL SECURITY;
ALTER TABLE call_transcripts ENABLE ROW LEVEL SECURITY;
ALTER TABLE call_segments ENABLE ROW LEVEL SECURITY;
ALTER TABLE recordings ENABLE ROW LEVEL SECURITY;
ALTER TABLE recording_bookmarks ENABLE ROW LEVEL SECURITY;
ALTER TABLE objection_detections ENABLE ROW LEVEL SECURITY;
ALTER TABLE coaching_suggestions ENABLE ROW LEVEL SECURITY;
ALTER TABLE deal_scores ENABLE ROW LEVEL SECURITY;
ALTER TABLE deal_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE lead_scores ENABLE ROW LEVEL SECURITY;
ALTER TABLE playbooks ENABLE ROW LEVEL SECURITY;
ALTER TABLE playbook_steps ENABLE ROW LEVEL SECURITY;
ALTER TABLE contact_interactions ENABLE ROW LEVEL SECURITY;
ALTER TABLE call_analytics ENABLE ROW LEVEL SECURITY;
ALTER TABLE analytics_snapshots ENABLE ROW LEVEL SECURITY;
ALTER TABLE crm_connections ENABLE ROW LEVEL SECURITY;
ALTER TABLE crm_sync_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_decision_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE api_keys ENABLE ROW LEVEL SECURITY;

-- Service role bypass (for backend operations)
CREATE POLICY "service_role_bypass" ON tenants FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON users FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON teams FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON contacts FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON deals FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON leads FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON calls FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON call_transcripts FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON call_segments FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON recordings FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON recording_bookmarks FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON objection_detections FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON coaching_suggestions FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON deal_scores FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON deal_history FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON lead_scores FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON playbooks FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON playbook_steps FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON contact_interactions FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON call_analytics FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON analytics_snapshots FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON crm_connections FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON crm_sync_logs FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON notifications FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON audit_logs FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON ai_decision_logs FOR ALL USING (TRUE) WITH CHECK (TRUE);
CREATE POLICY "service_role_bypass" ON api_keys FOR ALL USING (TRUE) WITH CHECK (TRUE);

-- ============================================================
-- UPDATED_AT TRIGGER
-- ============================================================

CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_tenants_updated_at BEFORE UPDATE ON tenants FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER trg_users_updated_at BEFORE UPDATE ON users FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER trg_teams_updated_at BEFORE UPDATE ON teams FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER trg_contacts_updated_at BEFORE UPDATE ON contacts FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER trg_deals_updated_at BEFORE UPDATE ON deals FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER trg_leads_updated_at BEFORE UPDATE ON leads FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER trg_calls_updated_at BEFORE UPDATE ON calls FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER trg_recordings_updated_at BEFORE UPDATE ON recordings FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER trg_playbooks_updated_at BEFORE UPDATE ON playbooks FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER trg_playbook_steps_updated_at BEFORE UPDATE ON playbook_steps FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER trg_crm_connections_updated_at BEFORE UPDATE ON crm_connections FOR EACH ROW EXECUTE FUNCTION update_updated_at();
