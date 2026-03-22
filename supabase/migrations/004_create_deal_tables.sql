-- DealPulse: Deal tables — deals, deal_scores, deal_history

CREATE TABLE deals (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  owner_id uuid NOT NULL REFERENCES users(id),
  contact_id uuid,
  title text NOT NULL,
  company_name text NOT NULL,
  value numeric(12,2),
  currency text DEFAULT 'USD',
  stage deal_stage_enum NOT NULL DEFAULT 'prospecting',
  current_score integer DEFAULT 0,
  score_trend text DEFAULT 'stable',
  risk_factors jsonb DEFAULT '[]',
  expected_close_date date,
  next_steps text,
  total_calls integer DEFAULT 0,
  last_call_at timestamptz,
  crm_external_id text,
  crm_provider crm_provider_enum,
  crm_sync_status sync_status_enum DEFAULT 'not_configured',
  crm_last_synced_at timestamptz,
  metadata jsonb DEFAULT '{}',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  closed_at timestamptz,
  deleted_at timestamptz
);

-- Add FK from calls to deals now that deals exists
ALTER TABLE calls ADD CONSTRAINT fk_calls_deal FOREIGN KEY (deal_id) REFERENCES deals(id);

CREATE TABLE deal_scores (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  deal_id uuid NOT NULL REFERENCES deals(id),
  call_id uuid REFERENCES calls(id),
  score integer NOT NULL,
  previous_score integer,
  factors jsonb NOT NULL,
  risk_factors jsonb DEFAULT '[]',
  model_version text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE deal_history (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  deal_id uuid NOT NULL REFERENCES deals(id),
  event_type text NOT NULL,
  previous_value text,
  new_value text,
  details jsonb,
  actor_id uuid REFERENCES users(id),
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX idx_deals_org ON deals(organization_id);
CREATE INDEX idx_deals_owner ON deals(owner_id);
CREATE INDEX idx_deals_stage ON deals(stage);
CREATE INDEX idx_deals_score ON deals(current_score);
CREATE INDEX idx_deals_close_date ON deals(expected_close_date);
CREATE INDEX idx_deals_deleted ON deals(deleted_at);
CREATE INDEX idx_deal_scores_deal_date ON deal_scores(deal_id, created_at);
CREATE INDEX idx_deal_scores_org ON deal_scores(organization_id);
CREATE INDEX idx_deal_history_deal ON deal_history(deal_id);
CREATE INDEX idx_deal_history_org ON deal_history(organization_id);
