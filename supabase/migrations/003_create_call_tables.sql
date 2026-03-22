-- DealPulse: Call tables — calls, call_transcripts, call_segments

CREATE TABLE calls (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  deal_id uuid NOT NULL,
  contact_id uuid,
  rep_id uuid NOT NULL REFERENCES users(id),
  call_type call_type_enum NOT NULL,
  status call_status_enum NOT NULL DEFAULT 'created',
  started_at timestamptz,
  ended_at timestamptz,
  duration_seconds integer,
  recording_url text,
  recording_size_bytes bigint,
  deal_score_at_start integer,
  deal_score_at_end integer,
  objection_count integer DEFAULT 0,
  suggestions_delivered integer DEFAULT 0,
  suggestions_accepted integer DEFAULT 0,
  talk_to_listen_ratio float,
  disposition text,
  notes text,
  metadata jsonb DEFAULT '{}',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE call_transcripts (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  call_id uuid NOT NULL REFERENCES calls(id),
  speaker speaker_enum NOT NULL,
  text text NOT NULL,
  timestamp_start float NOT NULL,
  timestamp_end float,
  is_final boolean DEFAULT true,
  confidence float,
  chunk_index integer NOT NULL,
  word_count integer,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE call_segments (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  call_id uuid NOT NULL REFERENCES calls(id),
  speaker speaker_enum NOT NULL,
  start_time float NOT NULL,
  end_time float NOT NULL,
  duration_seconds float NOT NULL,
  word_count integer,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX idx_calls_org ON calls(organization_id);
CREATE INDEX idx_calls_deal ON calls(deal_id);
CREATE INDEX idx_calls_rep ON calls(rep_id);
CREATE INDEX idx_calls_status ON calls(status);
CREATE INDEX idx_calls_started ON calls(started_at);
CREATE INDEX idx_transcripts_call_chunk ON call_transcripts(call_id, chunk_index);
CREATE INDEX idx_transcripts_org ON call_transcripts(organization_id);
CREATE INDEX idx_transcripts_call_ts ON call_transcripts(call_id, timestamp_start);
CREATE INDEX idx_segments_call ON call_segments(call_id);
