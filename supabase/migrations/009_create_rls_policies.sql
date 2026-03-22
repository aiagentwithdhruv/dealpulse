-- DealPulse: Row Level Security policies for all tenant-scoped tables

-- Enable RLS on all tables
ALTER TABLE tenants ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE teams ENABLE ROW LEVEL SECURITY;
ALTER TABLE calls ENABLE ROW LEVEL SECURITY;
ALTER TABLE call_transcripts ENABLE ROW LEVEL SECURITY;
ALTER TABLE call_segments ENABLE ROW LEVEL SECURITY;
ALTER TABLE deals ENABLE ROW LEVEL SECURITY;
ALTER TABLE deal_scores ENABLE ROW LEVEL SECURITY;
ALTER TABLE deal_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE contacts ENABLE ROW LEVEL SECURITY;
ALTER TABLE leads ENABLE ROW LEVEL SECURITY;
ALTER TABLE lead_scores ENABLE ROW LEVEL SECURITY;
ALTER TABLE contact_interactions ENABLE ROW LEVEL SECURITY;
ALTER TABLE playbooks ENABLE ROW LEVEL SECURITY;
ALTER TABLE playbook_steps ENABLE ROW LEVEL SECURITY;
ALTER TABLE objection_detections ENABLE ROW LEVEL SECURITY;
ALTER TABLE coaching_suggestions ENABLE ROW LEVEL SECURITY;
ALTER TABLE crm_connections ENABLE ROW LEVEL SECURITY;
ALTER TABLE crm_sync_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE recordings ENABLE ROW LEVEL SECURITY;
ALTER TABLE analytics_snapshots ENABLE ROW LEVEL SECURITY;
ALTER TABLE notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE api_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_decision_logs ENABLE ROW LEVEL SECURITY;

-- Tenant isolation policy template (applied to all business tables)
-- Note: The backend uses service role key which bypasses RLS.
-- These policies protect against direct Supabase client access.

CREATE POLICY tenant_isolation_deals ON deals
  USING (organization_id = current_setting('app.current_organization_id')::uuid);

CREATE POLICY tenant_isolation_calls ON calls
  USING (organization_id = current_setting('app.current_organization_id')::uuid);

CREATE POLICY tenant_isolation_users ON users
  USING (organization_id = current_setting('app.current_organization_id')::uuid);

CREATE POLICY tenant_isolation_teams ON teams
  USING (organization_id = current_setting('app.current_organization_id')::uuid);

CREATE POLICY tenant_isolation_contacts ON contacts
  USING (organization_id = current_setting('app.current_organization_id')::uuid);

CREATE POLICY tenant_isolation_leads ON leads
  USING (organization_id = current_setting('app.current_organization_id')::uuid);

CREATE POLICY tenant_isolation_playbooks ON playbooks
  USING (organization_id = current_setting('app.current_organization_id')::uuid);

CREATE POLICY tenant_isolation_recordings ON recordings
  USING (organization_id = current_setting('app.current_organization_id')::uuid);

CREATE POLICY tenant_isolation_notifications ON notifications
  USING (organization_id = current_setting('app.current_organization_id')::uuid);

CREATE POLICY tenant_isolation_audit ON audit_logs
  USING (organization_id = current_setting('app.current_organization_id')::uuid);
