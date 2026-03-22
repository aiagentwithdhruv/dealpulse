# API Specification: DealPulse — Real-Time AI Sales Intelligence Engine

## Overview

This document defines the API surface for DealPulse. The backend is FastAPI (Python). **API consumers:** (1) **Sales Rep Dashboard** — web (Next.js); (2) **Manager Dashboard** — web (Next.js); (3) **Admin Panel** — web (Next.js). All three are role-gated views consuming the same versioned APIs; admin-only and manager-only endpoints are protected by RBAC. See docs/PRD.md for feature context.

---

## Base and Conventions

- **Base URL:** `https://<api-host>/api/v1` (or per environment).
- **Versioning:** URL path `/api/v1`; new breaking changes under `/api/v2`.
- **Auth:** JWT via Supabase Auth (`Authorization: Bearer <token>`) or API key (`X-API-Key` header) for developer access (post-MVP).
- **Tenant Context:** Extracted from JWT `organization_id` claim; applied to all queries via RLS.
- **Responses:** JSON; consistent envelope:
  - Success: `{"data": {...}, "message": "ok"}`
  - List: `{"data": [...], "total": 100, "next_cursor": "...", "has_more": true}`
  - Error: `{"code": "RESOURCE_NOT_FOUND", "message": "Deal not found", "details": {...}}`
- **Status codes:** 200 OK, 201 Created, 204 No Content, 400 Bad Request, 401 Unauthorized, 403 Forbidden, 404 Not Found, 409 Conflict, 429 Too Many Requests, 500 Internal Server Error.
- **Pagination:** Cursor-based (default) or offset-based. Parameters: `cursor`, `limit` (default 20, max 100).
- **Rate limiting:** Applied to all authenticated endpoints; 429 with `Retry-After` header when exceeded.
- **Idempotency:** Support `Idempotency-Key` header for POST operations where duplicate submission is a risk (call creation, deal creation, CRM sync).
- **Common Query Params:** `sort_by`, `sort_order` (asc/desc), `created_after`, `created_before`, `search` (full-text where applicable).

---

## 1. Auth

| Method | Path | Description | Access |
|--------|------|-------------|--------|
| POST | `/auth/signup` | Create account (email, password, org name) | Public |
| POST | `/auth/login` | Login, returns JWT + refresh token | Public |
| POST | `/auth/refresh` | Refresh JWT using refresh token | Authenticated |
| POST | `/auth/logout` | Invalidate refresh token | Authenticated |
| GET | `/auth/me` | Get current user profile + role + org | Authenticated |
| PATCH | `/auth/me` | Update profile (display_name, avatar, notification_preferences) | Authenticated |
| POST | `/auth/invite` | Invite user to org (email, role) | Admin |
| POST | `/auth/accept-invite` | Accept org invite (token) | Public |

**Request — POST `/auth/login`:**
```json
{ "email": "rep@company.com", "password": "..." }
```

**Response — 200:**
```json
{
  "data": {
    "access_token": "eyJ...",
    "refresh_token": "...",
    "expires_in": 3600,
    "user": {
      "id": "uuid",
      "email": "rep@company.com",
      "display_name": "Alex Rep",
      "role": "rep",
      "organization_id": "uuid",
      "organization_name": "Acme Corp"
    }
  }
}
```

**Errors:** 401 Invalid credentials, 403 Account disabled.

---

## 2. Calls

| Method | Path | Description | Access |
|--------|------|-------------|--------|
| GET | `/calls` | List calls (filters: rep_id, deal_id, status, date range; pagination) | Rep, Manager, Admin |
| GET | `/calls/{id}` | Get call detail (metadata, transcript summary, objections, score, analytics) | Rep (own), Manager, Admin |
| POST | `/calls` | Create/register a new call (deal_id, contact_id, call_type) | Rep |
| PATCH | `/calls/{id}` | Update call (notes, disposition) | Rep (own), Manager |
| DELETE | `/calls/{id}` | Soft-delete call | Admin |
| POST | `/calls/{id}/start` | Start call (initiates Deepgram stream, sets status to 'active') | Rep (own) |
| POST | `/calls/{id}/end` | End call (closes stream, triggers post-call analytics) | Rep (own) |
| GET | `/calls/{id}/transcript` | Get full transcript (paginated, with timestamps and speaker labels) | Rep (own), Manager, Admin |
| GET | `/calls/{id}/transcript/search` | Search within transcript (query param: `q`) | Rep (own), Manager, Admin |
| GET | `/calls/{id}/analytics` | Get post-call analytics (summary, key moments, metrics) | Rep (own), Manager, Admin |
| GET | `/calls/{id}/objections` | List objections detected in this call | Rep (own), Manager, Admin |
| GET | `/calls/{id}/suggestions` | List coaching suggestions generated for this call | Rep (own), Manager, Admin |
| GET | `/calls/{id}/recording` | Get presigned S3 URL for call recording playback | Rep (own), Manager, Admin |
| GET | `/calls/active` | List currently active calls (for manager live monitoring) | Manager, Admin |

**Request — POST `/calls`:**
```json
{
  "deal_id": "uuid",
  "contact_id": "uuid",
  "call_type": "outbound",
  "notes": "Follow-up on pricing discussion"
}
```

**Response — 201:**
```json
{
  "data": {
    "id": "uuid",
    "deal_id": "uuid",
    "rep_id": "uuid",
    "status": "created",
    "ws_url": "/api/v1/ws/calls/{id}/live",
    "created_at": "2026-03-22T10:00:00Z"
  }
}
```

**Response — GET `/calls/{id}/analytics`:**
```json
{
  "data": {
    "call_id": "uuid",
    "summary": "Discussed pricing for enterprise tier. Prospect raised budget concerns but was interested in ROI data...",
    "key_moments": [
      { "timestamp": 120.5, "type": "objection", "text": "Price is too high for our budget", "resolution": "Offered annual discount" },
      { "timestamp": 340.2, "type": "commitment", "text": "Will schedule demo with CTO" },
      { "timestamp": 510.0, "type": "question", "text": "What's the implementation timeline?" }
    ],
    "action_items": [
      { "text": "Send enterprise pricing doc with ROI analysis", "owner": "rep" },
      { "text": "Schedule CTO demo for next Tuesday", "owner": "prospect" }
    ],
    "metrics": {
      "talk_to_listen_ratio": 0.45,
      "filler_word_count": 12,
      "questions_asked_by_rep": 8,
      "questions_asked_by_prospect": 5,
      "duration_seconds": 847
    },
    "deal_score": 72,
    "deal_score_change": 8,
    "model_used": "gpt-4o",
    "generated_at": "2026-03-22T10:15:00Z"
  }
}
```

---

## 3. Deals

| Method | Path | Description | Access |
|--------|------|-------------|--------|
| GET | `/deals` | List deals (filters: stage, owner_id, score_range, value_range, date range; pagination) | Rep, Manager, Admin |
| GET | `/deals/{id}` | Get deal detail (with current score, contacts, last call summary) | Rep (own), Manager, Admin |
| POST | `/deals` | Create deal (title, value, stage, contact_id, etc.) | Rep, Manager |
| PATCH | `/deals/{id}` | Update deal (stage, value, owner, notes, custom fields, expected_close_date) | Rep (own), Manager |
| DELETE | `/deals/{id}` | Soft-delete deal | Admin |
| GET | `/deals/{id}/score` | Get current deal score with factor breakdown | Rep (own), Manager, Admin |
| GET | `/deals/{id}/score/history` | Get deal score history (time series) | Rep (own), Manager, Admin |
| POST | `/deals/{id}/score/refresh` | Trigger manual score recalculation | Rep (own), Manager |
| GET | `/deals/{id}/calls` | List all calls for this deal (with summaries) | Rep (own), Manager, Admin |
| GET | `/deals/{id}/timeline` | Unified timeline: calls, score changes, stage changes, CRM syncs, notes | Rep (own), Manager, Admin |
| GET | `/deals/{id}/risk-factors` | Current risk factors for this deal | Rep (own), Manager, Admin |
| GET | `/deals/pipeline` | Pipeline view: deals grouped by stage with aggregate stats | Manager, Admin |
| GET | `/deals/forecast` | Revenue forecast: weighted pipeline, confidence bands, best/worst case | Manager, Admin |
| GET | `/deals/at-risk` | List deals at risk (score below threshold, stalled, declining) | Manager, Admin |

**Request — POST `/deals`:**
```json
{
  "title": "Acme Corp - Enterprise License",
  "company_name": "Acme Corp",
  "contact_id": "uuid",
  "value": 50000,
  "currency": "USD",
  "stage": "discovery",
  "expected_close_date": "2026-06-30",
  "crm_external_id": "opp_12345"
}
```

**Response — GET `/deals/{id}/score`:**
```json
{
  "data": {
    "deal_id": "uuid",
    "current_score": 72,
    "previous_score": 65,
    "trend": "improving",
    "factors": {
      "engagement_level": { "score": 80, "weight": 0.20, "signals": ["8 questions asked", "active discussion"] },
      "objection_handling": { "score": 70, "weight": 0.25, "signals": ["2/3 objections resolved"] },
      "next_steps_commitment": { "score": 60, "weight": 0.20, "signals": ["Demo scheduled with CTO"] },
      "stakeholder_involvement": { "score": 90, "weight": 0.15, "signals": ["CTO mentioned", "VP present"] },
      "recency": { "score": 85, "weight": 0.10, "signals": ["Call 2 days ago"] },
      "stage_progression": { "score": 50, "weight": 0.10, "signals": ["14 days in current stage"] }
    },
    "risk_factors": ["Long time in demo stage"],
    "model_version": "heuristic_v1",
    "last_updated_at": "2026-03-22T10:14:00Z"
  }
}
```

**Deal Stages Enum:** `prospecting`, `qualification`, `discovery`, `demo`, `proposal`, `negotiation`, `closed_won`, `closed_lost`

---

## 4. Leads

| Method | Path | Description | Access |
|--------|------|-------------|--------|
| GET | `/leads` | List leads (filters: status, score_range, source, owner_id; pagination) | Rep, Manager, Admin |
| GET | `/leads/{id}` | Get lead detail (with score breakdown, interaction history) | Rep (own), Manager, Admin |
| POST | `/leads` | Create lead (name, email, company, source, etc.) | Rep, Manager |
| PATCH | `/leads/{id}` | Update lead (status, owner, notes, custom fields) | Rep (own), Manager |
| DELETE | `/leads/{id}` | Soft-delete lead | Admin |
| GET | `/leads/{id}/score` | Get lead score with factor breakdown | Rep (own), Manager, Admin |
| GET | `/leads/{id}/score/history` | Lead score history (time series) | Rep (own), Manager, Admin |
| POST | `/leads/{id}/convert` | Convert lead to deal (creates deal, links contact) | Rep, Manager |
| GET | `/leads/{id}/interactions` | List all interactions (calls, emails, notes) for this lead | Rep (own), Manager, Admin |
| POST | `/leads/enrich` | Trigger lead enrichment (firmographic data lookup) — post-MVP | Manager, Admin |

**Lead Status Enum:** `new`, `contacted`, `qualified`, `unqualified`, `converted`, `nurturing`, `lost`

**Response — GET `/leads/{id}/score`:**
```json
{
  "data": {
    "lead_id": "uuid",
    "score": 78,
    "factors": {
      "icp_match": { "score": 85, "weight": 0.30, "signals": ["SaaS company", "51-200 employees", "VP title"] },
      "engagement": { "score": 72, "weight": 0.25, "signals": ["2 calls", "asked 6 questions"] },
      "intent": { "score": 80, "weight": 0.25, "signals": ["Mentioned budget approval", "Asked about timeline"] },
      "recency": { "score": 65, "weight": 0.20, "signals": ["Last interaction 5 days ago"] }
    },
    "is_hot": false,
    "decay_applied": false,
    "last_updated_at": "2026-03-21T14:00:00Z"
  }
}
```

---

## 5. Contacts

| Method | Path | Description | Access |
|--------|------|-------------|--------|
| GET | `/contacts` | List contacts (filters: company, role, search; pagination) | Rep, Manager, Admin |
| GET | `/contacts/{id}` | Get contact detail (with interaction history summary) | Rep, Manager, Admin |
| POST | `/contacts` | Create contact (name, email, phone, company, title) | Rep, Manager |
| PATCH | `/contacts/{id}` | Update contact | Rep, Manager |
| DELETE | `/contacts/{id}` | Soft-delete contact | Admin |
| GET | `/contacts/{id}/interactions` | List interactions: calls, deals, notes (unified timeline) | Rep, Manager, Admin |
| GET | `/contacts/{id}/deals` | List deals associated with this contact | Rep, Manager, Admin |
| GET | `/contacts/{id}/calls` | List calls with this contact | Rep, Manager, Admin |

---

## 6. CRM Sync (Phase 2)

| Method | Path | Description | Access |
|--------|------|-------------|--------|
| GET | `/crm/connections` | List CRM connections for this org | Admin |
| POST | `/crm/connections` | Create CRM connection (provider, credentials, field mapping) | Admin |
| PATCH | `/crm/connections/{id}` | Update connection config (field mapping, sync rules) | Admin |
| DELETE | `/crm/connections/{id}` | Remove CRM connection | Admin |
| POST | `/crm/connections/{id}/test` | Test CRM connection (validate credentials + permissions) | Admin |
| POST | `/crm/sync` | Trigger manual sync (body: deal_id or "all") | Admin, Manager |
| GET | `/crm/sync/status` | Get sync status (last sync time, pending, error count) | Admin, Manager |
| GET | `/crm/sync/logs` | List sync logs (paginated, filterable by status, deal_id) | Admin |
| POST | `/crm/sync/resolve-conflict` | Resolve sync conflict (body: conflict_id, resolution: "dealpulse" or "crm") | Admin |
| GET | `/crm/field-mappings` | Get field mapping configuration | Admin |
| PUT | `/crm/field-mappings` | Update field mapping configuration | Admin |

**CRM Provider Enum:** `salesforce`, `hubspot`, `zoho`

**Request — POST `/crm/connections`:**
```json
{
  "provider": "hubspot",
  "credentials": {
    "api_key": "pat-xxx"
  },
  "field_mapping": {
    "deal_stage": "dealstage",
    "deal_score": "hs_deal_score",
    "next_steps": "next_step_",
    "call_notes": "hs_note_body"
  },
  "auto_sync": false,
  "sync_on_call_end": true
}
```

---

## 7. Analytics

| Method | Path | Description | Access |
|--------|------|-------------|--------|
| GET | `/analytics/dashboard` | Aggregated dashboard: pipeline summary, call stats, score distribution, forecast | Manager, Admin |
| GET | `/analytics/pipeline` | Pipeline analytics: stage conversion rates, velocity, stuck deals, drop-off | Manager, Admin |
| GET | `/analytics/reps` | Rep performance: calls made, win rate, avg deal size, objection handling rate | Manager, Admin |
| GET | `/analytics/reps/{id}` | Individual rep performance detail | Manager, Admin, Rep (own) |
| GET | `/analytics/calls` | Call analytics: volume trends, duration distribution, coaching usage | Manager, Admin |
| GET | `/analytics/objections` | Objection analytics: frequency by type, resolution rate, correlation with outcomes | Manager, Admin |
| GET | `/analytics/deal-scores` | Score distribution, accuracy vs actual outcomes, trend analysis | Manager, Admin |
| GET | `/analytics/leads` | Lead analytics: conversion rates, score distribution, source effectiveness | Manager, Admin |
| GET | `/analytics/coaching` | Coaching effectiveness: suggestion acceptance rate, outcome impact | Manager, Admin |
| GET | `/analytics/forecast` | Revenue forecast: weighted pipeline, confidence bands, period comparison | Manager, Admin |

**Common Query Params:** `period` (7d, 30d, 90d, custom), `team_id`, `rep_id`, `start_date`, `end_date`

**Response — GET `/analytics/dashboard`:**
```json
{
  "data": {
    "period": "last_30_days",
    "pipeline": {
      "total_deals": 45,
      "total_value": 2500000,
      "weighted_value": 1250000,
      "deals_by_stage": { "discovery": 12, "demo": 8, "proposal": 5, "negotiation": 3 },
      "at_risk_count": 7,
      "stalled_count": 3
    },
    "calls": {
      "total_calls": 234,
      "avg_duration_minutes": 18.5,
      "avg_objections_per_call": 2.1,
      "coaching_suggestions_delivered": 412,
      "suggestion_acceptance_rate": 0.68
    },
    "scores": {
      "avg_deal_score": 62,
      "score_improving_count": 18,
      "score_declining_count": 7,
      "median_score": 58
    },
    "forecast": {
      "expected_revenue": 1250000,
      "best_case": 1800000,
      "worst_case": 750000,
      "confidence": 0.72
    },
    "performance": {
      "win_rate": 0.32,
      "avg_deal_cycle_days": 34,
      "objection_resolution_rate": 0.75
    }
  }
}
```

---

## 8. Playbooks

| Method | Path | Description | Access |
|--------|------|-------------|--------|
| GET | `/playbooks` | List playbooks (filters: type, stage, is_active; pagination) | Rep, Manager, Admin |
| GET | `/playbooks/{id}` | Get playbook detail (with steps and effectiveness metrics) | Rep, Manager, Admin |
| POST | `/playbooks` | Create playbook (title, type, stages, description) | Manager, Admin |
| PATCH | `/playbooks/{id}` | Update playbook metadata | Manager, Admin |
| DELETE | `/playbooks/{id}` | Soft-delete playbook | Admin |
| GET | `/playbooks/{id}/steps` | List playbook steps (ordered) | Rep, Manager, Admin |
| POST | `/playbooks/{id}/steps` | Add step to playbook (title, content, objection_responses, order) | Manager, Admin |
| PATCH | `/playbooks/{id}/steps/{step_id}` | Update playbook step | Manager, Admin |
| DELETE | `/playbooks/{id}/steps/{step_id}` | Remove step from playbook | Manager, Admin |
| POST | `/playbooks/{id}/steps/reorder` | Reorder steps (body: ordered step_id list) | Manager, Admin |
| GET | `/playbooks/{id}/effectiveness` | Playbook effectiveness: win rate when used, avg score impact | Manager, Admin |

**Playbook Type Enum:** `discovery`, `demo`, `negotiation`, `closing`, `objection_handling`, `competitive`, `custom`

---

## 9. Recordings

| Method | Path | Description | Access |
|--------|------|-------------|--------|
| GET | `/recordings` | List recordings (filters: rep_id, deal_id, date, duration, outcome; pagination) | Rep (own), Manager, Admin |
| GET | `/recordings/{id}` | Get recording metadata + call summary | Rep (own), Manager, Admin |
| GET | `/recordings/{id}/playback` | Get presigned S3 URL for audio playback (expires in 1h) | Rep (own), Manager, Admin |
| GET | `/recordings/{id}/transcript` | Get transcript synced with recording timestamps | Rep (own), Manager, Admin |
| POST | `/recordings/{id}/bookmarks` | Add bookmark at timestamp with note | Rep (own), Manager |
| GET | `/recordings/{id}/bookmarks` | List bookmarks for this recording | Rep (own), Manager, Admin |
| DELETE | `/recordings/{id}/bookmarks/{bookmark_id}` | Remove bookmark | Rep (own), Manager |
| POST | `/recordings/{id}/share` | Generate shareable link (with expiry, permission level) | Rep (own), Manager |
| GET | `/recordings/search` | Search recordings by transcript content (full-text search, query param: `q`) | Rep (own), Manager, Admin |

---

## 10. AI / Coaching

| Method | Path | Description | Access |
|--------|------|-------------|--------|
| POST | `/ai/coaching/suggest` | Generate coaching suggestion (body: objection_text, deal_context, call_id) | Rep, Manager |
| POST | `/ai/coaching/analyze-call` | Trigger or retrieve call analysis (body: call_id) | Rep (own), Manager |
| POST | `/ai/scoring/deal` | Compute or refresh deal score (body: deal_id) | Rep, Manager |
| POST | `/ai/scoring/lead` | Compute or refresh lead score (body: lead_id) | Rep, Manager |
| POST | `/ai/detect-objections` | Run objection detection on text input (testing/manual) | Rep, Manager, Admin |
| GET | `/ai/decision-logs` | List AI decision logs (filters: type, call_id, deal_id, date; pagination) | Admin |
| GET | `/ai/decision-logs/{id}` | Get AI decision log detail (model, tokens, cost, latency, decision) | Admin |
| GET | `/ai/costs` | AI cost summary: total spend, by model, by operation type, trend | Admin |
| GET | `/ai/costs/breakdown` | Detailed cost breakdown: per-call costs, per-deal costs, daily trend | Admin |

**Request — POST `/ai/coaching/suggest`:**
```json
{
  "call_id": "uuid",
  "objection_text": "That's more than we budgeted for this quarter",
  "objection_type": "pricing",
  "deal_context": {
    "stage": "proposal",
    "value": 50000,
    "previous_objections": ["timing"]
  }
}
```

**Response — 200:**
```json
{
  "data": {
    "suggestion_id": "uuid",
    "suggested_response": "I understand budget constraints. Let me share how our customers typically see 3x ROI within the first quarter, which more than covers the investment...",
    "playbook_reference": {
      "playbook_id": "uuid",
      "step_title": "Pricing Objection Handling"
    },
    "confidence": 0.89,
    "model": "gpt-4o",
    "cost_usd": 0.025,
    "latency_ms": 1450
  }
}
```

---

## 11. Admin

| Method | Path | Description | Access |
|--------|------|-------------|--------|
| GET | `/admin/organization` | Get org settings (name, plan, limits, AI config) | Admin |
| PATCH | `/admin/organization` | Update org settings (name, recording retention, etc.) | Admin |
| GET | `/admin/users` | List users in org (with roles, status, team) | Admin |
| POST | `/admin/users/invite` | Invite user to org (email, role, team_id) | Admin |
| PATCH | `/admin/users/{id}` | Update user (role, status, team) | Admin |
| DELETE | `/admin/users/{id}` | Deactivate user (soft-delete) | Admin |
| GET | `/admin/teams` | List teams (with member count, manager) | Admin, Manager |
| POST | `/admin/teams` | Create team (name, manager_id) | Admin |
| PATCH | `/admin/teams/{id}` | Update team (name, manager, add/remove members) | Admin |
| DELETE | `/admin/teams/{id}` | Delete team (reassign members first) | Admin |
| GET | `/admin/config/ai` | Get AI configuration (models, thresholds, scoring weights) | Admin |
| PATCH | `/admin/config/ai` | Update AI configuration | Admin |
| GET | `/admin/config/notifications` | Get notification configuration (event types, channels) | Admin |
| PATCH | `/admin/config/notifications` | Update notification configuration | Admin |
| GET | `/admin/api-keys` | List API keys (masked, with last_used_at) | Admin |
| POST | `/admin/api-keys` | Create API key (returns raw key once, then only hash stored) | Admin |
| DELETE | `/admin/api-keys/{id}` | Revoke API key | Admin |
| GET | `/admin/audit-logs` | List audit logs (filters: actor_id, action, resource_type, date; pagination) | Admin |
| GET | `/admin/usage` | Usage analytics: calls/month, AI cost, storage used, active users, plan limits | Admin |

**AI Config Response:**
```json
{
  "data": {
    "objection_detection": {
      "enabled": true,
      "model": "claude-3-haiku",
      "confidence_threshold": 0.7,
      "batch_interval_seconds": 5
    },
    "coaching_suggestions": {
      "enabled": true,
      "model": "gpt-4o",
      "max_suggestions_per_call": 10,
      "cache_ttl_seconds": 3600
    },
    "deal_scoring": {
      "enabled": true,
      "method": "heuristic",
      "weights": {
        "objection_resolution": 0.25,
        "engagement": 0.20,
        "sentiment": 0.15,
        "stage_progression": 0.15,
        "recency": 0.15,
        "stakeholder_count": 0.10
      },
      "at_risk_threshold": 30,
      "stale_days_threshold": 14
    },
    "lead_scoring": {
      "enabled": true,
      "decay_points_per_week": 2,
      "hot_lead_threshold": 80
    },
    "post_call_summary": {
      "enabled": true,
      "model": "gpt-4o",
      "include_action_items": true,
      "include_key_moments": true
    }
  }
}
```

---

## 12. WebSocket Events (Live Coaching)

### Connection

```
WebSocket URL: wss://<api-host>/api/v1/ws/calls/{call_id}/live
Auth: JWT token as query param (?token=...) or first message
```

### Client → Server Events

| Event Type | Payload | Description |
|------------|---------|-------------|
| `audio_chunk` | `{"audio": "<base64>", "sample_rate": 16000}` | Audio data for transcription (browser-based recording) |
| `suggestion_feedback` | `{"suggestion_id": "uuid", "accepted": true, "rating": 4}` | Rep accepts/rejects coaching suggestion |
| `call_note` | `{"text": "Prospect seemed very interested in ROI", "timestamp": 123.45}` | Rep adds a manual note during the call |
| `end_call` | `{}` | Rep ends the call from client side |

### Server → Client Events

| Event Type | Payload | Description |
|------------|---------|-------------|
| `transcript_chunk` | `{"text": "...", "speaker": "prospect", "timestamp_start": 45.2, "timestamp_end": 48.7, "is_final": true, "confidence": 0.95}` | Real-time transcript segment from Deepgram |
| `objection_detected` | `{"objection_id": "uuid", "type": "pricing", "confidence": 0.87, "text": "...", "timestamp": 46.5}` | Objection detected by Haiku classifier |
| `coaching_suggestion` | `{"suggestion_id": "uuid", "objection_type": "pricing", "response": "...", "playbook_ref": {"id": "uuid", "step": "..."}}` | AI coaching suggestion for detected objection |
| `deal_score_update` | `{"deal_id": "uuid", "score": 68, "previous_score": 65, "trend": "improving", "factors": {...}}` | Updated deal score |
| `call_metric` | `{"metric": "talk_to_listen_ratio", "value": 0.62, "timestamp": 120.0}` | Periodic call metric update (every 60s) |
| `error` | `{"code": "DEEPGRAM_ERROR", "message": "Transcription stream interrupted"}` | Error during call processing |
| `call_ended` | `{"call_id": "uuid", "duration_seconds": 945, "final_score": 72}` | Call has been ended |

### Dashboard WebSocket

```
WebSocket URL: wss://<api-host>/api/v1/ws/dashboard
Auth: JWT token as query param (?token=...)
```

| Event Type | Payload | Description |
|------------|---------|-------------|
| `active_call_update` | `{"call_id": "uuid", "rep_name": "...", "deal_name": "...", "duration": 340, "score": 65, "objections": 2, "status": "active"}` | Active call status for manager view |
| `deal_score_changed` | `{"deal_id": "uuid", "new_score": 72, "previous_score": 65, "deal_name": "..."}` | Deal score changed notification |
| `deal_at_risk` | `{"deal_id": "uuid", "deal_name": "...", "score": 28, "risk_factors": [...]}` | Deal dropped below risk threshold |
| `call_ended_notification` | `{"call_id": "uuid", "rep_name": "...", "deal_name": "...", "final_score": 72}` | Call ended, analytics generating |

### Connection Lifecycle

```
1. Client connects to WebSocket with JWT
2. Server validates JWT, checks call ownership/permission (or dashboard access)
3. For live call: Server opens Deepgram WebSocket stream
4. Client streams audio OR server connects to external audio source (Twilio)
5. Server processes pipeline: transcription → objection detection → coaching → scoring
6. Server pushes events to all authorized viewers via Redis Pub/Sub fan-out
7. On call end: server closes Deepgram stream, enqueues post-call analytics
8. Server sends 'call_ended' event, closes WebSocket gracefully
```

---

## 13. Health Check

| Method | Path | Description | Access |
|--------|------|-------------|--------|
| GET | `/health` | Basic health check (returns 200 if API is running) | Public |
| GET | `/health/detailed` | Detailed health: DB, Redis, Deepgram, OpenAI, S3 connectivity | Admin |

**Response — GET `/health`:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2026-03-22T12:00:00Z"
}
```

**Response — GET `/health/detailed`:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2026-03-22T12:00:00Z",
  "uptime_seconds": 86400,
  "components": {
    "database": { "status": "healthy", "latency_ms": 12 },
    "redis": { "status": "healthy", "latency_ms": 3 },
    "deepgram": { "status": "healthy", "latency_ms": 45 },
    "openai": { "status": "healthy", "latency_ms": 120 },
    "s3": { "status": "healthy" }
  }
}
```

---

## Rate Limiting

| Endpoint Group | Limit |
|----------------|-------|
| Auth | 10 req/min per IP |
| Calls (create/start) | 30 req/min per user |
| WebSocket connections | 5 concurrent per user |
| AI endpoints (suggest, analyze, score) | 60 req/min per user |
| CRM sync | 10 req/min per org |
| Admin | 120 req/min per user |
| Analytics | 60 req/min per user |
| Health | No limit |

---

## Error Response Format

All errors follow this structure:

```json
{
  "code": "VALIDATION_ERROR",
  "message": "Human-readable error message",
  "details": {
    "field": "deal_id",
    "reason": "Must be a valid UUID"
  }
}
```

**Standard Error Codes:**

| Code | HTTP Status | Description |
|------|-------------|-------------|
| `VALIDATION_ERROR` | 400 | Invalid request body or parameters |
| `UNAUTHORIZED` | 401 | Missing or invalid authentication |
| `FORBIDDEN` | 403 | Insufficient permissions for this action |
| `RESOURCE_NOT_FOUND` | 404 | Requested resource does not exist |
| `CONFLICT` | 409 | Resource conflict (e.g., CRM sync conflict, duplicate call) |
| `RATE_LIMITED` | 429 | Too many requests; check Retry-After header |
| `DEEPGRAM_ERROR` | 502 | Deepgram API error (transcription failure) |
| `OPENAI_ERROR` | 502 | OpenAI API error (coaching/summary failure) |
| `CRM_ERROR` | 502 | CRM API error (sync failure) |
| `INTERNAL_ERROR` | 500 | Unexpected server error |

---

## References

- **PRD:** docs/PRD.md
- **Architecture:** docs/ARCHITECTURE.md
- **DB schema:** docs/DB_SCHEMA.md
- **Deployment:** docs/DEPLOYMENT.md
