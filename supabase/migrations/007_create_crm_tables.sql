-- DealPulse: CRM tables — connections and sync logs

CREATE TABLE crm_connections (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id) UNIQUE,
  provider crm_provider_enum NOT NULL,
  credentials_encrypted text NOT NULL,
  base_url text,
  field_mapping jsonb NOT NULL,
  auto_sync boolean DEFAULT false,
  sync_on_call_end boolean DEFAULT true,
  enabled boolean DEFAULT true,
  last_tested_at timestamptz,
  last_sync_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE crm_sync_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  deal_id uuid NOT NULL REFERENCES deals(id),
  call_id uuid REFERENCES calls(id),
  provider crm_provider_enum NOT NULL,
  direction text NOT NULL,
  status text NOT NULL,
  fields_synced jsonb,
  crm_external_id text,
  conflict_details jsonb,
  error text,
  synced_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX idx_crm_conn_org ON crm_connections(organization_id);
CREATE INDEX idx_crm_sync_org ON crm_sync_logs(organization_id);
CREATE INDEX idx_crm_sync_deal ON crm_sync_logs(deal_id);
CREATE INDEX idx_crm_sync_status ON crm_sync_logs(status);
