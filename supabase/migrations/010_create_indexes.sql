-- DealPulse: Additional composite indexes for performance

-- Full-text search on transcripts
CREATE INDEX idx_transcripts_text_gin ON call_transcripts USING gin(to_tsvector('english', text));

-- Date-range queries
CREATE INDEX idx_calls_created ON calls(created_at);
CREATE INDEX idx_deals_created ON deals(created_at);
CREATE INDEX idx_leads_created ON leads(created_at);
CREATE INDEX idx_contacts_created ON contacts(created_at);

-- Analytics date range
CREATE INDEX idx_analytics_period ON analytics_snapshots(period_start);

-- Notifications time-based
CREATE INDEX idx_notifications_created ON notifications(created_at);

-- AI logs date range
CREATE INDEX idx_ai_logs_created ON ai_decision_logs(created_at);
