-- DealPulse: Lead tables — leads, lead_scores, contacts, contact_interactions

CREATE TABLE contacts (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  first_name text NOT NULL,
  last_name text,
  email text,
  phone text,
  company_name text,
  title text,
  linkedin_url text,
  metadata jsonb DEFAULT '{}',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz
);

-- Add FK from deals and calls to contacts now
ALTER TABLE deals ADD CONSTRAINT fk_deals_contact FOREIGN KEY (contact_id) REFERENCES contacts(id);
ALTER TABLE calls ADD CONSTRAINT fk_calls_contact FOREIGN KEY (contact_id) REFERENCES contacts(id);

CREATE TABLE leads (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  owner_id uuid REFERENCES users(id),
  contact_id uuid REFERENCES contacts(id),
  first_name text NOT NULL,
  last_name text,
  email text,
  phone text,
  company_name text,
  company_size text,
  industry text,
  title text,
  source text,
  status lead_status_enum NOT NULL DEFAULT 'new',
  score integer DEFAULT 0,
  score_factors jsonb DEFAULT '{}',
  last_interaction_at timestamptz,
  converted_deal_id uuid REFERENCES deals(id),
  metadata jsonb DEFAULT '{}',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz
);

CREATE TABLE lead_scores (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  lead_id uuid NOT NULL REFERENCES leads(id),
  score integer NOT NULL,
  previous_score integer,
  factors jsonb NOT NULL,
  decay_applied boolean DEFAULT false,
  model_version text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE contact_interactions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  contact_id uuid NOT NULL REFERENCES contacts(id),
  interaction_type text NOT NULL,
  reference_id uuid,
  reference_type text,
  summary text,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX idx_contacts_org ON contacts(organization_id);
CREATE INDEX idx_contacts_email ON contacts(email);
CREATE INDEX idx_contacts_company ON contacts(company_name);
CREATE INDEX idx_leads_org ON leads(organization_id);
CREATE INDEX idx_leads_owner ON leads(owner_id);
CREATE INDEX idx_leads_status ON leads(status);
CREATE INDEX idx_leads_score ON leads(score);
CREATE INDEX idx_lead_scores_lead_date ON lead_scores(lead_id, created_at);
CREATE INDEX idx_interactions_contact ON contact_interactions(contact_id);
