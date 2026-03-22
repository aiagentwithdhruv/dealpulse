# Database Schema: DealPulse — Real-Time AI Sales Intelligence Engine

## Overview

The application uses **Supabase (PostgreSQL + pgvector)** as the primary data store. This document describes the logical schema for DealPulse. All schema changes must be applied via migrations. Data is consumed by Sales Rep, Manager, and Admin dashboards — all role-gated within the same web app. See docs/PRD.md for feature details.

---

## Conventions

- **Primary keys:** UUID `id` for all main entities (`gen_random_uuid()`).
- **Timestamps:** `created_at`, `updated_at` (timestamptz, NOT NULL, DEFAULT now()) on all core tables.
- **Soft delete:** Use `deleted_at` (timestamptz, nullable) where soft delete is required; filter in queries.
- **Tenancy:** Include `organization_id` on all business data tables; enforce via RLS.
- **Indexes:** Add indexes for foreign keys, common filters (status, organization_id, created_at), and search.
- **Naming:** snake_case for all columns and tables. Singular table names for entities, plural for collections.

---

## Enums (PostgreSQL)

```sql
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
```

---

## Core Entities

### tenants

- **Purpose:** Multi-tenant organization isolation; one row per customer org.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK, DEFAULT gen_random_uuid() |
| `name` | text | NOT NULL |
| `slug` | text | NOT NULL, UNIQUE |
| `plan` | text | DEFAULT 'starter' |
| `settings` | jsonb | DEFAULT '{}' — AI config, thresholds, recording retention, notification prefs |
| `deepgram_api_key_encrypted` | text | nullable (org can provide their own key) |
| `recording_retention_days` | integer | DEFAULT 365 |
| `max_calls_per_month` | integer | DEFAULT 500 |
| `max_seats` | integer | DEFAULT 5 |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |
| `updated_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `slug` (unique).

### users

- **Purpose:** Identity for all roles (admin, manager, rep, viewer). Links to Supabase Auth.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK, DEFAULT gen_random_uuid() |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `auth_id` | uuid | Supabase Auth user ID, UNIQUE |
| `email` | text | NOT NULL |
| `display_name` | text | NOT NULL |
| `role` | user_role_enum | NOT NULL |
| `team_id` | uuid | FK -> teams, nullable |
| `status` | text | DEFAULT 'active' (active, invited, deactivated) |
| `avatar_url` | text | nullable |
| `notification_preferences` | jsonb | DEFAULT '{}' |
| `metadata` | jsonb | DEFAULT '{}' |
| `last_active_at` | timestamptz | nullable |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |
| `updated_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `organization_id`, `email` (unique per org), `role`, `team_id`, `auth_id` (unique).

### teams

- **Purpose:** Team hierarchy (managers -> reps). A rep belongs to one team.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `name` | text | NOT NULL |
| `manager_id` | uuid | FK -> users, nullable |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |
| `updated_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `organization_id`, `manager_id`.

### calls

- **Purpose:** Individual sales call record with metadata and aggregated metrics.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `deal_id` | uuid | FK -> deals, NOT NULL |
| `contact_id` | uuid | FK -> contacts, nullable |
| `rep_id` | uuid | FK -> users, NOT NULL |
| `call_type` | call_type_enum | NOT NULL |
| `status` | call_status_enum | NOT NULL, DEFAULT 'created' |
| `started_at` | timestamptz | nullable (set when call starts) |
| `ended_at` | timestamptz | nullable |
| `duration_seconds` | integer | nullable (computed on end) |
| `recording_url` | text | nullable (S3 key or presigned URL path) |
| `recording_size_bytes` | bigint | nullable |
| `deal_score_at_start` | integer | nullable |
| `deal_score_at_end` | integer | nullable |
| `objection_count` | integer | DEFAULT 0 |
| `suggestions_delivered` | integer | DEFAULT 0 |
| `suggestions_accepted` | integer | DEFAULT 0 |
| `talk_to_listen_ratio` | float | nullable |
| `disposition` | text | nullable (connected, voicemail, no_answer, cancelled) |
| `notes` | text | nullable |
| `metadata` | jsonb | DEFAULT '{}' |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |
| `updated_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `organization_id`, `deal_id`, `contact_id`, `rep_id`, `status`, `started_at`, `created_at`.

### call_transcripts

- **Purpose:** Chunked transcript segments from real-time Deepgram transcription.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `call_id` | uuid | FK -> calls, NOT NULL |
| `speaker` | speaker_enum | NOT NULL |
| `text` | text | NOT NULL |
| `timestamp_start` | float | NOT NULL (seconds from call start) |
| `timestamp_end` | float | nullable |
| `is_final` | boolean | DEFAULT true |
| `confidence` | float | nullable (Deepgram STT confidence) |
| `chunk_index` | integer | NOT NULL |
| `word_count` | integer | nullable |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `(call_id, chunk_index)` composite, `organization_id`, `(call_id, timestamp_start)` composite.
- **Full-text search:** GIN index on `text` column for transcript search.

### call_segments

- **Purpose:** Aggregated speaking segments for talk-to-listen ratio and timeline analysis.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `call_id` | uuid | FK -> calls, NOT NULL |
| `speaker` | speaker_enum | NOT NULL |
| `start_time` | float | NOT NULL (seconds) |
| `end_time` | float | NOT NULL (seconds) |
| `duration_seconds` | float | NOT NULL |
| `word_count` | integer | nullable |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `call_id`, `organization_id`.

### deals

- **Purpose:** Sales opportunity/deal being tracked through pipeline stages.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `owner_id` | uuid | FK -> users, NOT NULL (rep who owns the deal) |
| `contact_id` | uuid | FK -> contacts, nullable |
| `title` | text | NOT NULL |
| `company_name` | text | NOT NULL |
| `value` | numeric(12,2) | nullable |
| `currency` | text | DEFAULT 'USD' |
| `stage` | deal_stage_enum | NOT NULL, DEFAULT 'prospecting' |
| `current_score` | integer | DEFAULT 0 (0-100) |
| `score_trend` | text | DEFAULT 'stable' (improving, declining, stable) |
| `risk_factors` | jsonb | DEFAULT '[]' (array of risk descriptions) |
| `expected_close_date` | date | nullable |
| `next_steps` | text | nullable |
| `total_calls` | integer | DEFAULT 0 |
| `last_call_at` | timestamptz | nullable |
| `crm_external_id` | text | nullable (CRM opportunity ID) |
| `crm_provider` | crm_provider_enum | nullable |
| `crm_sync_status` | sync_status_enum | DEFAULT 'not_configured' |
| `crm_last_synced_at` | timestamptz | nullable |
| `metadata` | jsonb | DEFAULT '{}' |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |
| `updated_at` | timestamptz | NOT NULL, DEFAULT now() |
| `closed_at` | timestamptz | nullable |
| `deleted_at` | timestamptz | nullable |

- **Indexes:** `organization_id`, `owner_id`, `contact_id`, `stage`, `current_score`, `expected_close_date`, `crm_external_id`, `created_at`, `deleted_at`.

### deal_scores

- **Purpose:** Historical deal score snapshots. One record per scoring event.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `deal_id` | uuid | FK -> deals, NOT NULL |
| `call_id` | uuid | FK -> calls, nullable (null for manual/scheduled recalculation) |
| `score` | integer | NOT NULL (0-100) |
| `previous_score` | integer | nullable |
| `factors` | jsonb | NOT NULL (factor breakdown with scores and signals) |
| `risk_factors` | jsonb | DEFAULT '[]' |
| `model_version` | text | NOT NULL (e.g., 'heuristic_v1', 'xgboost_v1') |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `(deal_id, created_at)` composite, `organization_id`, `call_id`.

### deal_history

- **Purpose:** Audit trail for deal stage changes and significant events.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `deal_id` | uuid | FK -> deals, NOT NULL |
| `event_type` | text | NOT NULL (stage_change, score_change, owner_change, value_change, note_added, crm_synced) |
| `previous_value` | text | nullable |
| `new_value` | text | nullable |
| `details` | jsonb | nullable |
| `actor_id` | uuid | FK -> users, nullable (null for system events) |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `deal_id`, `organization_id`, `event_type`, `created_at`.

### leads

- **Purpose:** Prospective leads before conversion to deals.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `owner_id` | uuid | FK -> users, nullable |
| `contact_id` | uuid | FK -> contacts, nullable |
| `first_name` | text | NOT NULL |
| `last_name` | text | nullable |
| `email` | text | nullable |
| `phone` | text | nullable |
| `company_name` | text | nullable |
| `company_size` | text | nullable |
| `industry` | text | nullable |
| `title` | text | nullable |
| `source` | text | nullable (inbound, outbound, referral, website, event) |
| `status` | lead_status_enum | NOT NULL, DEFAULT 'new' |
| `score` | integer | DEFAULT 0 (0-100) |
| `score_factors` | jsonb | DEFAULT '{}' (breakdown by factor) |
| `last_interaction_at` | timestamptz | nullable |
| `converted_deal_id` | uuid | FK -> deals, nullable (set on conversion) |
| `metadata` | jsonb | DEFAULT '{}' |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |
| `updated_at` | timestamptz | NOT NULL, DEFAULT now() |
| `deleted_at` | timestamptz | nullable |

- **Indexes:** `organization_id`, `owner_id`, `status`, `score`, `source`, `created_at`.

### lead_scores

- **Purpose:** Historical lead score snapshots for trend analysis.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `lead_id` | uuid | FK -> leads, NOT NULL |
| `score` | integer | NOT NULL (0-100) |
| `previous_score` | integer | nullable |
| `factors` | jsonb | NOT NULL |
| `decay_applied` | boolean | DEFAULT false |
| `model_version` | text | NOT NULL |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `(lead_id, created_at)` composite, `organization_id`.

### contacts

- **Purpose:** People associated with deals and leads (prospects, decision-makers).

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `first_name` | text | NOT NULL |
| `last_name` | text | nullable |
| `email` | text | nullable |
| `phone` | text | nullable |
| `company_name` | text | nullable |
| `title` | text | nullable |
| `linkedin_url` | text | nullable |
| `metadata` | jsonb | DEFAULT '{}' |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |
| `updated_at` | timestamptz | NOT NULL, DEFAULT now() |
| `deleted_at` | timestamptz | nullable |

- **Indexes:** `organization_id`, `email`, `company_name`, `created_at`.

### contact_interactions

- **Purpose:** Track all interactions with a contact across calls and deals.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `contact_id` | uuid | FK -> contacts, NOT NULL |
| `interaction_type` | text | NOT NULL (call, email, note, meeting) |
| `reference_id` | uuid | nullable (call_id or deal_id) |
| `reference_type` | text | nullable (call, deal) |
| `summary` | text | nullable |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `contact_id`, `organization_id`, `interaction_type`, `created_at`.

### playbooks

- **Purpose:** Sales playbooks with coaching templates for different deal stages.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `title` | text | NOT NULL |
| `description` | text | nullable |
| `playbook_type` | playbook_type_enum | NOT NULL |
| `applicable_stages` | jsonb | DEFAULT '[]' (array of deal_stage_enum values) |
| `is_active` | boolean | DEFAULT true |
| `times_used` | integer | DEFAULT 0 |
| `win_rate_when_used` | float | nullable |
| `created_by` | uuid | FK -> users, NOT NULL |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |
| `updated_at` | timestamptz | NOT NULL, DEFAULT now() |
| `deleted_at` | timestamptz | nullable |

- **Indexes:** `organization_id`, `playbook_type`, `is_active`, `created_at`.

### playbook_steps

- **Purpose:** Individual steps within a playbook, ordered.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `playbook_id` | uuid | FK -> playbooks, NOT NULL |
| `title` | text | NOT NULL |
| `content` | text | NOT NULL (coaching content/script) |
| `objection_responses` | jsonb | DEFAULT '{}' (objection_type -> response text) |
| `order_index` | integer | NOT NULL |
| `duration_minutes` | integer | nullable (suggested time) |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |
| `updated_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `(playbook_id, order_index)` composite, `organization_id`.

### coaching_suggestions

- **Purpose:** AI-generated coaching suggestions for detected objections during calls.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `call_id` | uuid | FK -> calls, NOT NULL |
| `objection_id` | uuid | FK -> objection_detections, NOT NULL |
| `playbook_step_id` | uuid | FK -> playbook_steps, nullable (if sourced from playbook) |
| `coaching_type` | coaching_type_enum | NOT NULL, DEFAULT 'objection_response' |
| `text` | text | NOT NULL (the suggestion content) |
| `accepted` | boolean | nullable (null = no feedback yet) |
| `edited_text` | text | nullable (if rep modified before using) |
| `rating` | integer | nullable (1-5 stars) |
| `model_used` | text | NOT NULL |
| `input_tokens` | integer | nullable |
| `output_tokens` | integer | nullable |
| `cost_usd` | float | nullable |
| `latency_ms` | integer | nullable |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `organization_id`, `call_id`, `objection_id`, `accepted`, `created_at`.

### objection_detections

- **Purpose:** Detected objections from calls, linked to transcript segments.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `call_id` | uuid | FK -> calls, NOT NULL |
| `deal_id` | uuid | FK -> deals, NOT NULL |
| `objection_type` | objection_type_enum | NOT NULL |
| `custom_type_name` | text | nullable (when type = 'custom') |
| `text` | text | NOT NULL (transcript excerpt that triggered detection) |
| `confidence` | float | NOT NULL (0-1.0) |
| `timestamp_seconds` | float | NOT NULL (seconds from call start) |
| `resolved` | boolean | DEFAULT false |
| `resolution_text` | text | nullable (how it was resolved, from transcript) |
| `model_used` | text | NOT NULL |
| `cost_usd` | float | nullable |
| `latency_ms` | integer | nullable |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `organization_id`, `call_id`, `deal_id`, `objection_type`, `confidence`, `created_at`.

### crm_connections

- **Purpose:** CRM connection configuration per organization.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL, UNIQUE |
| `provider` | crm_provider_enum | NOT NULL |
| `credentials_encrypted` | text | NOT NULL (encrypted API key / OAuth tokens) |
| `base_url` | text | nullable |
| `field_mapping` | jsonb | NOT NULL (DealPulse field -> CRM field) |
| `auto_sync` | boolean | DEFAULT false |
| `sync_on_call_end` | boolean | DEFAULT true |
| `enabled` | boolean | DEFAULT true |
| `last_tested_at` | timestamptz | nullable |
| `last_sync_at` | timestamptz | nullable |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |
| `updated_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `organization_id` (unique).

### crm_sync_logs

- **Purpose:** CRM sync execution history and audit trail.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `deal_id` | uuid | FK -> deals, NOT NULL |
| `call_id` | uuid | FK -> calls, nullable |
| `provider` | crm_provider_enum | NOT NULL |
| `direction` | text | NOT NULL (outbound, inbound) |
| `status` | text | NOT NULL (pending, success, failed, conflict) |
| `fields_synced` | jsonb | nullable (list of field names) |
| `crm_external_id` | text | nullable |
| `conflict_details` | jsonb | nullable (if conflict, what differed) |
| `error` | text | nullable |
| `synced_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `organization_id`, `deal_id`, `status`, `synced_at`.

### recordings

- **Purpose:** Call recording metadata with S3 references.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `call_id` | uuid | FK -> calls, NOT NULL, UNIQUE |
| `s3_key` | text | NOT NULL |
| `s3_bucket` | text | NOT NULL |
| `size_bytes` | bigint | nullable |
| `duration_seconds` | integer | nullable |
| `format` | text | DEFAULT 'webm' |
| `retention_until` | date | nullable (auto-computed from org retention policy) |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `organization_id`, `call_id` (unique), `retention_until`.

---

## Supporting Tables

### analytics_snapshots

- **Purpose:** Pre-computed analytics aggregates for dashboard performance.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `snapshot_type` | text | NOT NULL (daily_pipeline, weekly_team, monthly_summary) |
| `period_start` | date | NOT NULL |
| `period_end` | date | NOT NULL |
| `data` | jsonb | NOT NULL (aggregated metrics) |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `organization_id`, `snapshot_type`, `period_start`.

### notifications

- **Purpose:** In-app notifications for reps and managers.

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `user_id` | uuid | FK -> users, NOT NULL |
| `type` | notification_type_enum | NOT NULL |
| `title` | text | NOT NULL |
| `body` | text | nullable |
| `link` | text | nullable (deep link to relevant page) |
| `reference_id` | uuid | nullable (deal_id, call_id, etc.) |
| `reference_type` | text | nullable (deal, call, lead) |
| `read` | boolean | DEFAULT false |
| `read_at` | timestamptz | nullable |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `(user_id, read)` composite, `organization_id`, `created_at`.

### audit_logs

- **Purpose:** Audit trail for user actions (RBAC, compliance, debugging).

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `actor_id` | uuid | FK -> users, nullable (null for system actions) |
| `action` | text | NOT NULL (e.g., deal.created, call.started, user.invited) |
| `resource_type` | text | NOT NULL (deal, call, user, playbook, crm_connection, etc.) |
| `resource_id` | uuid | nullable |
| `details` | jsonb | nullable (additional context) |
| `ip_address` | text | nullable |
| `user_agent` | text | nullable |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `organization_id`, `actor_id`, `resource_type`, `action`, `created_at`.

### api_keys

- **Purpose:** API key management for developer/partner access (post-MVP).

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `name` | text | NOT NULL |
| `key_hash` | text | NOT NULL (SHA-256 hash; raw key never stored) |
| `key_prefix` | text | NOT NULL (first 8 chars for identification) |
| `scopes` | jsonb | DEFAULT '["read"]' (read, write, admin) |
| `expires_at` | timestamptz | nullable |
| `last_used_at` | timestamptz | nullable |
| `created_by` | uuid | FK -> users, NOT NULL |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `organization_id`, `key_hash` (unique).

### ai_decision_logs

- **Purpose:** Audit trail for every AI decision (compliance, debugging, cost tracking).

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PK |
| `organization_id` | uuid | FK -> tenants, NOT NULL |
| `call_id` | uuid | FK -> calls, nullable |
| `deal_id` | uuid | FK -> deals, nullable |
| `lead_id` | uuid | FK -> leads, nullable |
| `decision_type` | text | NOT NULL (objection_detection, coaching_suggestion, deal_scoring, lead_scoring, post_call_summary, call_analytics) |
| `model` | text | NOT NULL (e.g., gpt-4o, claude-3-haiku, heuristic_v1) |
| `input_tokens` | integer | nullable |
| `output_tokens` | integer | nullable |
| `decision` | jsonb | NOT NULL (the actual decision/output) |
| `confidence` | float | nullable |
| `cost_usd` | float | nullable |
| `latency_ms` | integer | nullable |
| `success` | boolean | DEFAULT true |
| `error` | text | nullable |
| `created_at` | timestamptz | NOT NULL, DEFAULT now() |

- **Indexes:** `organization_id`, `decision_type`, `call_id`, `deal_id`, `created_at`.
- **Note:** Distinct from `audit_logs` (user actions). This tracks AI-specific decisions for model improvement and cost monitoring.

---

## Row Level Security (RLS)

Enable RLS on all tenant-scoped tables. Policy pattern:

```sql
-- Tenant isolation (all tables)
ALTER TABLE deals ENABLE ROW LEVEL SECURITY;

CREATE POLICY "tenant_isolation" ON deals
  USING (organization_id = current_setting('app.current_organization_id')::uuid);

-- Role-based read access (rep sees own, manager/admin sees all)
CREATE POLICY "rep_sees_own_deals" ON deals
  FOR SELECT
  USING (
    organization_id = current_setting('app.current_organization_id')::uuid
    AND (
      owner_id = current_setting('app.current_user_id')::uuid
      OR current_setting('app.current_user_role') IN ('admin', 'manager')
    )
  );

-- Rep can update own deals
CREATE POLICY "rep_updates_own_deals" ON deals
  FOR UPDATE
  USING (
    organization_id = current_setting('app.current_organization_id')::uuid
    AND (
      owner_id = current_setting('app.current_user_id')::uuid
      OR current_setting('app.current_user_role') IN ('admin', 'manager')
    )
  );
```

**RLS-enabled tables (all):** tenants, users, teams, calls, call_transcripts, call_segments, deals, deal_scores, deal_history, leads, lead_scores, contacts, contact_interactions, playbooks, playbook_steps, coaching_suggestions, objection_detections, crm_connections, crm_sync_logs, recordings, analytics_snapshots, notifications, audit_logs, api_keys, ai_decision_logs.

**Key access patterns:**
- **All tables:** `organization_id` must match current tenant
- **Reps:** See their own deals, calls, leads; managers and admins see all within org
- **Admin-only writes:** crm_connections, api_keys, tenants settings
- **Admin-only reads:** ai_decision_logs, audit_logs, api_keys

---

## Relationship Diagram

```
tenants
    |
    +-- users (organization_id)
    |     |
    |     +-- teams (manager_id -> users)
    |
    +-- deals (organization_id, owner_id -> users, contact_id -> contacts)
    |     |
    |     +-- calls (deal_id, rep_id -> users, contact_id -> contacts)
    |     |     |
    |     |     +-- call_transcripts (call_id)
    |     |     +-- call_segments (call_id)
    |     |     +-- objection_detections (call_id, deal_id)
    |     |     |     +-- coaching_suggestions (objection_id, call_id)
    |     |     +-- deal_scores (call_id, deal_id)
    |     |     +-- recordings (call_id, UNIQUE)
    |     |
    |     +-- deal_history (deal_id)
    |     +-- crm_sync_logs (deal_id)
    |
    +-- leads (organization_id, owner_id -> users, contact_id -> contacts)
    |     +-- lead_scores (lead_id)
    |
    +-- contacts (organization_id)
    |     +-- contact_interactions (contact_id)
    |
    +-- playbooks (organization_id, created_by -> users)
    |     +-- playbook_steps (playbook_id)
    |
    +-- crm_connections (organization_id, UNIQUE)
    +-- analytics_snapshots (organization_id)
    +-- notifications (organization_id, user_id -> users)
    +-- audit_logs (organization_id, actor_id -> users)
    +-- api_keys (organization_id, created_by -> users)
    +-- ai_decision_logs (organization_id, call_id, deal_id, lead_id)
```

**Total tables: 25**

---

## Migration Strategy

1. All schema changes via Supabase migrations (`supabase db push` or migration files)
2. Enums created first, then tables in dependency order
3. Seed data: 7 system objection types (pricing, timing, authority, need, competition, risk, status_quo)
4. Indexes created in same migration as table
5. RLS policies created after all tables exist
6. Backward-compatible changes only during rollouts (add columns as nullable, never remove)

---

## References

- **PRD:** docs/PRD.md
- **Architecture:** docs/ARCHITECTURE.md
- **API:** docs/API_SPEC.md
- **Deployment:** docs/DEPLOYMENT.md
