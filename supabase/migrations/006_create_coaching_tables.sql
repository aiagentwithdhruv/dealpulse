-- DealPulse: Coaching tables — playbooks, steps, suggestions, objections

CREATE TABLE playbooks (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  title text NOT NULL,
  description text,
  playbook_type playbook_type_enum NOT NULL,
  applicable_stages jsonb DEFAULT '[]',
  is_active boolean DEFAULT true,
  times_used integer DEFAULT 0,
  win_rate_when_used float,
  created_by uuid NOT NULL REFERENCES users(id),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz
);

CREATE TABLE playbook_steps (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  playbook_id uuid NOT NULL REFERENCES playbooks(id),
  title text NOT NULL,
  content text NOT NULL,
  objection_responses jsonb DEFAULT '{}',
  order_index integer NOT NULL,
  duration_minutes integer,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE objection_detections (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  call_id uuid NOT NULL REFERENCES calls(id),
  deal_id uuid NOT NULL REFERENCES deals(id),
  objection_type objection_type_enum NOT NULL,
  custom_type_name text,
  text text NOT NULL,
  confidence float NOT NULL,
  timestamp_seconds float NOT NULL,
  resolved boolean DEFAULT false,
  resolution_text text,
  model_used text NOT NULL,
  cost_usd float,
  latency_ms integer,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE coaching_suggestions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  call_id uuid NOT NULL REFERENCES calls(id),
  objection_id uuid REFERENCES objection_detections(id),
  playbook_step_id uuid REFERENCES playbook_steps(id),
  coaching_type coaching_type_enum NOT NULL DEFAULT 'objection_response',
  text text NOT NULL,
  accepted boolean,
  edited_text text,
  rating integer,
  model_used text NOT NULL,
  input_tokens integer,
  output_tokens integer,
  cost_usd float,
  latency_ms integer,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX idx_playbooks_org ON playbooks(organization_id);
CREATE INDEX idx_playbooks_type ON playbooks(playbook_type);
CREATE INDEX idx_playbook_steps_playbook ON playbook_steps(playbook_id, order_index);
CREATE INDEX idx_objections_call ON objection_detections(call_id);
CREATE INDEX idx_objections_deal ON objection_detections(deal_id);
CREATE INDEX idx_objections_type ON objection_detections(objection_type);
CREATE INDEX idx_suggestions_call ON coaching_suggestions(call_id);
CREATE INDEX idx_suggestions_objection ON coaching_suggestions(objection_id);
