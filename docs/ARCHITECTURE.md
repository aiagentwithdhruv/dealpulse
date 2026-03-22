# Architecture: DealPulse — Real-Time AI Sales Intelligence Engine

## Purpose

This document describes the high-level architecture for DealPulse. It aligns with the tech stack (Next.js, FastAPI, Supabase, Redis, Deepgram, OpenAI, AWS) and the feature set in docs/PRD.md. Implementation must place components in the correct layers described here.

---

## High-Level View

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  Clients: Sales Rep Dashboard (web), Manager Dashboard (web),               │
│           Admin Panel (web)                                                 │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  API Gateway / Load Balancer (AWS ALB)                                       │
│  TLS termination, WebSocket support (sticky sessions)                        │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
         ┌────────────────────────────┼────────────────────────────┐
         ▼                            ▼                            ▼
┌─────────────────┐         ┌─────────────────┐         ┌─────────────────┐
│  Next.js App    │         │  FastAPI Backend │         │  Webhooks /      │
│  (Rep + Manager │         │  (REST + WS)    │         │  Inbound         │
│   + Admin UI)   │         │                 │         │  (Deepgram,      │
│                 │         │                 │         │   CRM, Twilio)   │
└────────┬────────┘         └────────┬────────┘         └────────┬────────┘
         │                           │                            │
         │                           │    ┌───────────────────────┘
         │                           ▼    ▼
         │                  ┌─────────────────────────────────────────────────┐
         │                  │  Services Layer                                  │
         │                  │  ┌───────────┐ ┌────────────┐ ┌──────────────┐ │
         │                  │  │ Call       │ │ Objection  │ │ Coaching     │ │
         │                  │  │ Processing │ │ Detection  │ │ Suggestion   │ │
         │                  │  └───────────┘ └────────────┘ └──────────────┘ │
         │                  │  ┌───────────┐ ┌────────────┐ ┌──────────────┐ │
         │                  │  │ Deal      │ │ Analytics  │ │ CRM Sync     │ │
         │                  │  │ Scoring   │ │ & Reports  │ │ (Phase 2)    │ │
         │                  │  └───────────┘ └────────────┘ └──────────────┘ │
         │                  │  ┌───────────┐ ┌────────────┐ ┌──────────────┐ │
         │                  │  │ Lead      │ │ Playbook   │ │ Notification │ │
         │                  │  │ Scoring   │ │ Management │ │ Service      │ │
         │                  │  └───────────┘ └────────────┘ └──────────────┘ │
         │                  │  ┌───────────┐ ┌────────────┐                  │
         │                  │  │ RAG       │ │ Auth       │                  │
         │                  │  │ (Post-MVP)│ │ Service    │                  │
         │                  │  └───────────┘ └────────────┘                  │
         │                  └─────────────────────────────────────────────────┘
         │                                    │
         │                                    ▼
         │                  ┌─────────────────────────────────────────────────┐
         │                  │  Repositories / Integrations                     │
         │                  │  (Supabase, Redis, Deepgram, OpenAI, CRM APIs,   │
         │                  │   S3, SQS)                                       │
         │                  └─────────────────────────────────────────────────┘
         │                                    │
         ▼                                    ▼
┌─────────────────┐         ┌─────────────────────────────────────────────────┐
│  Supabase       │         │  External Services                               │
│  (PostgreSQL +  │         │  ┌──────────┐ ┌──────────┐ ┌──────────┐        │
│   pgvector,     │         │  │ Deepgram │ │ OpenAI   │ │ CRM APIs │        │
│   Auth, RLS)    │         │  │ (STT)    │ │ (LLM)    │ │ (SF/HS)  │        │
│                 │         │  └──────────┘ └──────────┘ └──────────┘        │
│  Redis          │         │  ┌──────────┐ ┌──────────┐                     │
│  (Cache, PubSub,│         │  │ AWS S3   │ │ AWS SQS  │                     │
│   Queues)       │         │  │(Records) │ │ (Jobs)   │                     │
└─────────────────┘         │  └──────────┘ └──────────┘                     │
                            └─────────────────────────────────────────────────┘
```

---

## Component Roles

### Interfaces (One App, Three Roles)

- **Sales Rep Dashboard:** Live call view (transcript, objections, suggestions, deal score), deal pipeline, personal metrics, post-call analytics, recording playback. Routes under `/dashboard/*`.
- **Manager Dashboard:** Team call monitoring (live calls with status), rep performance leaderboard, pipeline health, call review queue, coaching tools. Routes under `/manager/*`.
- **Admin Panel:** Organization setup, CRM configuration, user management, playbook management, AI threshold configuration, system monitoring, API keys. Routes under `/admin/*`.
- All three are role-gated views within the same Next.js application. RBAC enforced via middleware.

### Frontend (Next.js + TypeScript)

- **Responsibilities:** All web UI for rep, manager, and admin interfaces; real-time updates via WebSocket for live call data (transcript, objections, suggestions, deal score); call recording playback with synchronized transcript.
- **Communication:** REST to FastAPI for CRUD and config; WebSocket for live transcription, objection alerts, coaching suggestions, and deal score updates.
- **Layers:** `app/`, `components/`, `hooks/`, `lib/`, `services/`, `types/`.

### Backend (Python + FastAPI)

- **Responsibilities:** REST and WebSocket APIs; business logic in services; persistence via repositories; Deepgram audio streaming proxy; objection detection pipeline; coaching suggestion generation; deal scoring computation; CRM sync orchestration; analytics aggregation; notification dispatch.
- **Layers:**
  - **Routes:** HTTP and WebSocket entrypoints; thin — validation and dependency injection only.
  - **Services:** Call management, transcription, objection detection, coaching, deal scoring, lead scoring, analytics, CRM sync, playbook management, notification, knowledge base (post-MVP).
  - **Repositories:** Supabase (PostgreSQL) access; all DB access through this layer.
  - **Integrations:** Deepgram, OpenAI, CRM APIs (Salesforce/HubSpot/Zoho), S3, SQS; behind adapter interfaces.
  - **Core:** Config (pydantic-settings), security (JWT/RBAC), logging (structured JSON), middleware (CORS, tenant context).
  - **Workers:** Async job processors for post-call analytics, CRM sync, notification delivery.

### Data Stores

- **Supabase (PostgreSQL):** Source of truth for tenants, users, teams, deals, calls, transcripts, objections, suggestions, deal scores, leads, contacts, playbooks, analytics, recordings metadata, audit logs. Migrations and RLS for tenant isolation.
- **Redis:** Cache (deal scores, coaching suggestions, analytics aggregates, CRM field mappings), rate limiting, real-time pub/sub for WebSocket fan-out (multiple viewers on same call), async job queues.
- **pgvector:** Embeddings for knowledge base chunks (battle cards, playbooks) — post-MVP RAG retrieval.
- **AWS S3:** Call recordings (presigned URLs for playback), exported reports. Lifecycle policies for retention.
- **AWS SQS:** Async job queues for post-call analytics, CRM sync, batch notifications. Dead-letter queues for failed jobs.

### External Services

- **Deepgram:** Real-time speech-to-text; WebSocket streaming API; speaker diarization; Nova-2 model.
- **OpenAI:** Chat completions (coaching suggestions via GPT-4o, classification via Haiku), embeddings (KB search — post-MVP).
- **CRM APIs:** Salesforce REST API / HubSpot API / Zoho CRM API — bidirectional deal sync, activity logging, contact enrichment. Phase 2.
- **AWS:** S3 (recordings, exports), SQS (async jobs), ECS Fargate (compute), ALB (load balancing + WebSocket), CloudWatch (monitoring).
- **Twilio:** Optional phone bridge for call audio capture (VoIP integration).

---

## Cross-Cutting Concerns

- **AuthN/AuthZ:** Supabase Auth + JWT; RBAC (admin, manager, rep, viewer); least privilege at API layer; tenant isolation via RLS.
- **Observability:** Structured JSON logging with `request_id`, `call_id`, `deal_id`, `user_id`. Metrics: latency, AI usage, errors, call counts. CloudWatch dashboards and alarms. Sentry for error tracking.
- **Security:** No secrets in code; PII detection/masking in transcripts; audit logs for every AI decision; secure webhook validation; call recording consent management.
- **Multi-tenancy:** `organization_id` on every business table; RLS policies; tenant-scoped APIs and caches; no data leakage between organizations.
- **Cost Optimization:** Dual-LLM strategy — Haiku for classification ($0.001/detection), GPT-4o only for coaching reasoning ($0.01-$0.03/suggestion). Redis caching for common objection responses. Heuristic deal scoring (zero LLM cost).

---

## Key Flows

### Flow 1: Live Call with Real-Time Coaching

```
Sales Rep clicks "Start Call"
    |
    v
Frontend opens WebSocket to Backend (/ws/calls/{call_id}/live)
    |
    v
Backend opens WebSocket to Deepgram (streaming audio)
    |
    +---> Audio chunks streamed to Deepgram
    |
    v
Deepgram returns transcript chunks (every 1-3 seconds)
    |
    v
Backend: Transcription Service
    |---> Store transcript chunk in DB (call_transcripts table)
    |---> Forward transcript to Frontend via WebSocket (live display)
    |---> Publish to Redis channel (call:{call_id}:transcript) for fan-out
    |
    v
Backend: Objection Detection Service (batched, every 3-5 seconds)
    |---> Aggregate recent transcript window (last 30s of text)
    |---> Send to Haiku classifier with objection taxonomy prompt
    |---> If objection detected (confidence > 0.7):
    |         |---> Store objection in DB (objection_detections table)
    |         |---> Trigger Coaching Service
    |         |---> Push objection alert to Frontend via WebSocket
    |
    v
Backend: Coaching Suggestion Service
    |---> Check Redis cache (key: objection_type + context_hash)
    |---> If cache miss:
    |         |---> Retrieve deal context (stage, history, past objections)
    |         |---> Retrieve playbook steps matching current stage + objection type
    |         |---> Generate suggestion via GPT-4o (deal context + objection + transcript)
    |         |---> Cache result in Redis (TTL 1h)
    |---> Store suggestion in DB (coaching_suggestions table)
    |---> Push suggestion to Frontend via WebSocket
    |
    v
Backend: Deal Scoring Service (after each objection event OR every 60s)
    |---> Compute deal score from weighted signals:
    |         - Objection count and types (negative weight)
    |         - Objection resolution rate (positive weight)
    |         - Engagement signals (questions asked, next steps mentioned)
    |         - Talk-to-listen ratio (balanced = positive)
    |         - Stakeholder mentions (multi-threaded = positive)
    |         - Historical base (CRM stage, deal age)
    |---> Store score snapshot in DB (deal_scores table)
    |---> Push score update to Frontend via WebSocket
    |
    v
Frontend displays simultaneously:
    Left panel: Live transcript (speaker-diarized)
    Right panel: Coaching suggestions (highlighted by objection type)
    Top bar: Deal score (real-time, with trend indicator)
    Bottom: Objection timeline (mini-map of detected objections)
```

**Latency Targets:**
- Transcription: < 500ms (Deepgram real-time)
- Objection detection: < 1s (Haiku classifier)
- Coaching suggestion: < 2s (GPT-4o with context, or cache hit <100ms)
- Deal score update: < 500ms (heuristic computation, no LLM)

### Flow 2: Post-Call Analytics Generation

```
Rep clicks "End Call"
    |
    v
Backend: Call Service
    |---> Close Deepgram WebSocket stream
    |---> Mark call as 'completed' in DB (calls table)
    |---> Upload recording to S3 (if recorded)
    |---> Enqueue post-call analytics job (SQS or Redis queue)
    |
    v
Worker: Post-Call Analytics Service (async, typically 5-15s)
    |---> Retrieve full transcript from DB
    |---> Generate AI summary via GPT-4o:
    |         - Key discussion points
    |         - Decisions made
    |         - Action items with owners
    |         - Objections raised and how they were handled
    |         - Next steps agreed upon
    |---> Compute call metrics:
    |         - Talk-to-listen ratio (speaker diarization timestamps)
    |         - Filler word count (from transcript)
    |         - Question count by each party
    |         - Call duration, active speaking time
    |---> Generate key moments timeline:
    |         - Map objection detections to timestamps
    |         - Map commitments and decisions to timestamps
    |---> Store analytics in DB (call_analytics + analytics_snapshots)
    |---> Update deal record (final score, last_call_at, next_steps)
    |---> Trigger notification (report ready)
    |---> If CRM sync configured: enqueue CRM sync job
    |
    v
Frontend: Post-call view shows summary, key moments, score, recording link
```

### Flow 3: Deal Scoring Pipeline (Detailed)

```
Trigger: call ends, CRM data updated, manual refresh, or scheduled batch
    |
    v
Deal Scoring Service
    |---> Gather feature vector for deal:
    |
    |     Call Signals (from all calls on this deal):
    |         - Total call count
    |         - Avg sentiment per call
    |         - Objection count and resolution rate
    |         - Talk-to-listen ratio trend
    |         - Last call recency (days since last call)
    |
    |     Engagement Signals:
    |         - Prospect question count (engagement indicator)
    |         - Next steps commitment strength
    |         - Stakeholder count mentioned
    |         - Follow-up velocity (how fast does prospect respond?)
    |
    |     CRM / Pipeline Signals:
    |         - Current deal stage
    |         - Days in current stage
    |         - Deal value
    |         - Number of stage progressions
    |         - Historical win rate for this stage
    |
    |---> MVP: Apply weighted heuristic formula
    |         score = Σ (signal_i × weight_i) → normalize to 0-100
    |         weights configurable per tenant in settings
    |
    |---> Post-MVP: Apply XGBoost model
    |         - Feature vector → model.predict_proba()
    |         - Returns probability + confidence interval
    |
    |---> Compute risk factors:
    |         - If objection_resolution_rate < 0.5: "Unresolved objections"
    |         - If days_in_stage > avg + 1σ: "Stalled in stage"
    |         - If last_call_recency > 14 days: "Going cold"
    |         - If sentiment_trend < 0: "Declining sentiment"
    |
    |---> Store: deal_scores (score, factors, confidence, model_version)
    |---> Store: deal_history (score change event)
    |---> Cache: Redis (key: deal:{deal_id}:score, TTL 5 min)
    |
    v
If score crosses threshold (configurable):
    |---> Trigger alert via Notification Service
    |---> E.g., score dropped below 30 → "Deal at risk" alert to rep + manager
```

---

## AI/ML Pipeline Architecture

| Component | Model | Purpose | Cost/Call | Latency |
|-----------|-------|---------|-----------|---------|
| Transcription | Deepgram Nova-2 | Real-time STT with speaker diarization | ~$0.30/call (avg 15 min) | < 500ms per chunk |
| Objection Detection | Claude Haiku | Classify transcript chunks for objections | ~$0.005/call (5-10 classifications) | < 500ms |
| Coaching Suggestions | GPT-4o | Generate contextual response suggestions | ~$0.10-0.30/call (1-3 suggestions) | < 2s |
| Post-Call Summary | GPT-4o | Generate call summary + action items | ~$0.05-0.10/call | 5-10s (async) |
| Deal Scoring | Heuristic (MVP) / XGBoost (v2) | Predict deal close probability | ~$0 (local compute) | < 100ms |
| Lead Scoring | Haiku + heuristic | Classify intent + compute lead score | ~$0.002/lead update | < 500ms |
| KB Retrieval (v2) | OpenAI Embeddings | Battle card search during calls | ~$0.001/search | < 200ms |

**Total cost per call: ~$0.50-$0.80 (MVP)**

---

## Key Architectural Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Real-time STT provider | Deepgram (not Whisper) | Lowest latency streaming API (<500ms), speaker diarization built-in, WebSocket native. Whisper requires buffering full segments. |
| Objection classifier | Haiku (not fine-tuned model) | Fast, cheap ($0.001/classification), no training data needed for MVP, easy to iterate on prompt. Fine-tuning requires labeled data we don't have yet. |
| Deal scoring (MVP) | Heuristic weighted signals | No historical labeled data yet. ML model requires win/loss outcomes. Heuristic ships immediately and collects training data for v2 XGBoost model. |
| CRM sync approach | Application-level adapter pattern | Full control over field mapping, conflict resolution, error handling. No vendor lock-in (vs. iPaaS like Zapier). Supports custom logic per CRM. |
| Audio streaming arch | Backend proxies Deepgram WebSocket | Keeps Deepgram API key server-side. Enables server-side processing (objection detection, coaching) before forwarding to client. Single connection point. |
| WebSocket fan-out | Redis Pub/Sub | Multiple WebSocket connections (rep + manager viewing same call) need shared state. Redis Pub/Sub handles fan-out without coupling services. |
| Recording storage | S3 with presigned URLs | Cost-effective ($0.023/GB/month), highly durable, presigned URLs for secure playback without proxying audio through backend. |
| Frontend framework | Next.js 14+ (App Router) | SSR for dashboard pages, consistent with P1/P2 projects, mature WebSocket support, TypeScript native. |
| Cache strategy | Redis with intentional TTLs | Deal scores (5 min TTL), coaching suggestions (1h TTL), analytics (5 min TTL). Prevents stale data while reducing DB load. |

---

## Infrastructure

### Local Development
```
docker-compose.yml:
  - FastAPI backend (port 8000)
  - Next.js frontend (port 3000)
  - Redis (port 6379)
  - Supabase (external — cloud project for dev)
  - Deepgram (external — API key in .env)
  - OpenAI (external — API key in .env)
```

### Production (AWS)
```
AWS ECS Fargate:
  - Backend API service (FastAPI, 2+ tasks, auto-scaling on CPU/memory)
  - Worker service (async jobs: post-call analytics, CRM sync, notifications, 1+ tasks)

AWS ALB:
  - TLS termination (ACM certificate)
  - Path routing: /api/* → Backend, /* → Frontend (or Vercel)
  - WebSocket support enabled (sticky sessions for call connections)
  - Health check: /api/v1/health

AWS S3:
  - Bucket: dealpulse-recordings-{env} (call recordings, lifecycle: 90 days Standard → IA)
  - Bucket: dealpulse-exports-{env} (report exports)

AWS SQS:
  - post-call-analytics queue (+ DLQ)
  - crm-sync queue (+ DLQ)
  - notification-dispatch queue (+ DLQ)

Redis (ElastiCache):
  - Cache: deal scores, coaching suggestions, analytics aggregates
  - Pub/Sub: WebSocket fan-out for live call viewers
  - Queues: rate limiting counters

Supabase (external):
  - PostgreSQL + pgvector + Auth + RLS
  - Connection pooler (PgBouncer) for production

Deepgram (external):
  - Real-time STT streaming API (Nova-2 model)

OpenAI (external):
  - GPT-4o: coaching suggestions, post-call summaries
  - Haiku: objection classification, intent detection
  - Embeddings: KB search (post-MVP)
```

---

## Real-Time and Async

- **WebSocket:** Live call transcription, objection alerts, coaching suggestions, deal score updates, dashboard real-time metrics. ALB supports WebSocket with sticky sessions.
- **Redis Pub/Sub:** Fan-out for multiple viewers on same call (rep + manager). Channel pattern: `call:{call_id}:events`.
- **SQS Workers:** Async jobs for post-call analytics (GPT-4o summarization), CRM sync (API calls with retry), batch notifications, scheduled analytics aggregation.
- **Scheduled Jobs:** Daily pipeline snapshot, weekly team performance aggregation, lead score decay (daily).

---

## References

- **PRD:** docs/PRD.md
- **API:** docs/API_SPEC.md
- **Data model:** docs/DB_SCHEMA.md
- **Deployment:** docs/DEPLOYMENT.md
