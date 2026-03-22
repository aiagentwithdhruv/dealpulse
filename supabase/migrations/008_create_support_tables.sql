-- DealPulse: Support tables — recordings, analytics, notifications, audit, api_keys, ai_decision_logs

CREATE TABLE recordings (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  call_id uuid NOT NULL REFERENCES calls(id) UNIQUE,
  s3_key text NOT NULL,
  s3_bucket text NOT NULL,
  size_bytes bigint,
  duration_seconds integer,
  format text DEFAULT 'webm',
  retention_until date,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE analytics_snapshots (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  snapshot_type text NOT NULL,
  period_start date NOT NULL,
  period_end date NOT NULL,
  data jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE notifications (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  user_id uuid NOT NULL REFERENCES users(id),
  type notification_type_enum NOT NULL,
  title text NOT NULL,
  body text,
  link text,
  reference_id uuid,
  reference_type text,
  read boolean DEFAULT false,
  read_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE audit_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  actor_id uuid REFERENCES users(id),
  action text NOT NULL,
  resource_type text NOT NULL,
  resource_id uuid,
  details jsonb,
  ip_address text,
  user_agent text,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE api_keys (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  name text NOT NULL,
  key_hash text NOT NULL UNIQUE,
  key_prefix text NOT NULL,
  scopes jsonb DEFAULT '["read"]',
  expires_at timestamptz,
  last_used_at timestamptz,
  created_by uuid NOT NULL REFERENCES users(id),
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE ai_decision_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  call_id uuid REFERENCES calls(id),
  deal_id uuid REFERENCES deals(id),
  lead_id uuid REFERENCES leads(id),
  decision_type text NOT NULL,
  model text NOT NULL,
  input_tokens integer,
  output_tokens integer,
  decision jsonb NOT NULL,
  confidence float,
  cost_usd float,
  latency_ms integer,
  success boolean DEFAULT true,
  error text,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX idx_recordings_org ON recordings(organization_id);
CREATE INDEX idx_recordings_call ON recordings(call_id);
CREATE INDEX idx_analytics_org ON analytics_snapshots(organization_id);
CREATE INDEX idx_analytics_type ON analytics_snapshots(snapshot_type);
CREATE INDEX idx_notifications_user_read ON notifications(user_id, read);
CREATE INDEX idx_notifications_org ON notifications(organization_id);
CREATE INDEX idx_audit_org ON audit_logs(organization_id);
CREATE INDEX idx_audit_actor ON audit_logs(actor_id);
CREATE INDEX idx_audit_action ON audit_logs(action);
CREATE INDEX idx_api_keys_org ON api_keys(organization_id);
CREATE INDEX idx_api_keys_hash ON api_keys(key_hash);
CREATE INDEX idx_ai_logs_org ON ai_decision_logs(organization_id);
CREATE INDEX idx_ai_logs_type ON ai_decision_logs(decision_type);
CREATE INDEX idx_ai_logs_call ON ai_decision_logs(call_id);
CREATE INDEX idx_ai_logs_deal ON ai_decision_logs(deal_id);
