# Generation Prompt — DealPulse (P3)
> Timestamp: 2026-03-22
> Source: COMMON-PROMPT.md with PROJECT TAG: P3

---

You are the principal architect generating Phase 1 documentation for **P3: DealPulse** — a Real-Time AI Sales & Lead Intelligence Engine.

## Project Identity
- **Product Name:** DealPulse (Euron Course Project P3)
- **GitHub:** `aiagentwithdhruv/dealpulse`
- **Subdomain:** dealpulse.aiwithdhruv.com
- **Local Path:** `/Volumes/Dhruv_SSD/AIwithDhruv/Claude/Euron/Zero-to-Production-AI-Product-Engineering/sales-intelligence/`
- **Type:** AI-powered real-time sales coaching & lead intelligence SaaS
- **What it is:** An AI system that listens to sales calls in real time, guides reps with live suggestions, detects objections, and predicts deal outcomes.
- **Real-World Use:** B2B sales teams, call centers, CRM platforms.

## Full ML Suite (from PROJECTS.md)
- Live call transcription
- Objection detection (ML classifier)
- Real-time AI suggestions (GenAI)
- Deal probability prediction
- Churn & conversion models
- Post-call analytics

## Tech Stack (Common for all projects)
| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14+, TypeScript, Tailwind CSS |
| Backend | Python 3.11+, FastAPI, Pydantic v2 |
| Database | Supabase (PostgreSQL + pgvector) |
| Cache/Queue | Redis |
| AI | OpenAI API (GPT-4o for reasoning, Haiku for classification) |
| AI Orchestration | LangGraph (post-MVP) |
| Auth | Supabase Auth + JWT, RBAC |
| Deployment | Docker, AWS (ECS Fargate, ALB, S3, CloudFront) |
| Email | Resend / AWS SES |

## Additional Tech (Domain-specific)
- Audio processing: Deepgram (live transcription) or OpenAI Whisper
- Real-time: WebSockets for live coaching
- ML Models: XGBoost for deal scoring, classification models for objection detection
- CRM Integration: Salesforce, HubSpot, Zoho APIs

## Maps To (Dhruv's Work)
- Onsite Sales Intelligence (direct overlap)
- QuotaHit lead scoring pipeline
- scrape-leads, classify-leads, gmaps-leads skills

## Revenue Mapping
- Sellable as: Lead scoring SaaS / Sales coaching platform
- Price Range: $1-3K/mo retainer

## RULES
- DO NOT start coding. Only generate documentation files.
- Match the quality and depth of P1 (SupportIQ) reference docs.
- Each project is a sellable SaaS product.
- All database schemas must be multi-tenant (organization_id scoping + RLS).
- All APIs must be versioned (/api/v1/).
- Separate probabilistic AI (LLM decisions) from deterministic code (execution).
- Cost-optimize AI: use Haiku/cheap models for classification, GPT-4o only for reasoning.
- Design system colors same as P1: brand blue #0A66C2, bg #F3F6F8, surface #FFFFFF, etc.

## YOUR TASK: Generate ALL 7 files

### File 1: `docs/PRD.md`

Full product requirements document with:
- Problem statement (real $ pain points — sales teams waste $X per lost deal, managers have no visibility, reps miss objections)
- Core users table (Sales Rep, Sales Manager, Admin, CRM Admin, Team Lead)
- Core modules (15-18 feature areas with bullet points): Live Call Coaching, Call Transcription, Objection Detection, Deal Scoring, Pipeline Analytics, CRM Sync, Lead Scoring, Post-Call Reports, Real-Time Alerts, Conversation Intelligence, Playbook Management, Team Performance, Coaching Insights, Recording Library, Admin Panel, Notifications
- MVP scope (what to build NOW vs post-MVP)
- User flows (4-5 critical journeys: rep gets live coaching during call, manager reviews deal pipeline, post-call analysis, lead scoring, CRM sync)
- Milestones (5-6 phases)
- Pricing (Starter $500/mo, Pro $2K/mo, Enterprise $5K+)
- Success metrics

### File 2: `docs/ARCHITECTURE.md`

System architecture with:
- ASCII architecture diagram showing: Clients -> ALB -> Next.js + FastAPI -> Services (Call Processing, Scoring, RAG, CRM Sync, Analytics) -> Repos -> Supabase + Redis + OpenAI + Deepgram
- Layer breakdown
- Data flow for 3 flows: live call coaching, deal scoring pipeline, CRM sync
- AI/ML pipeline (Deepgram for STT, Haiku for classification/objection detection, GPT-4o for coaching suggestions, XGBoost for deal scoring)
- Key decisions with rationale
- Infrastructure details

### File 3: `docs/API_SPEC.md`

Full API specification with endpoint groups:
1. Auth (login, signup, refresh)
2. Calls (CRUD, start/end, transcription, coaching)
3. Deals (CRUD, scoring, pipeline, forecast)
4. Leads (CRUD, scoring, enrichment)
5. Contacts (CRUD, history)
6. CRM Sync (connect, sync, status)
7. Analytics (dashboard, agent performance, deal pipeline, conversion)
8. Playbooks (CRUD, coaching templates)
9. Recordings (list, playback, search)
10. AI/Coaching (suggest, analyze, score)
11. Admin (config, users, integrations)
12. WebSocket events for live coaching
13. Health check

### File 4: `docs/DB_SCHEMA.md`

Full database schema (20+ tables):
- tenants, users, teams, calls, call_transcripts, call_segments, deals, deal_scores, deal_history, leads, lead_scores, contacts, contact_interactions, playbooks, playbook_steps, coaching_suggestions, objection_detections, crm_connections, crm_sync_logs, recordings, analytics_snapshots, notifications, audit_logs, api_keys, ai_decision_logs
- All with organization_id scoping, RLS policies, indexes, enums
- Enums: call_status, deal_stage, lead_status, priority, objection_type, coaching_type, crm_provider, sync_status

### File 5: `docs/DEPLOYMENT.md`

Deployment guide matching P1's structure:
- Docker setup
- AWS ECS Fargate + ALB
- Environment variables
- CI/CD (GitHub Actions)
- Monitoring and health checks

### File 6: Updated `CLAUDE.md`

Rewrite to match P1 SupportIQ CLAUDE.md structure:
- Project Identity block
- Tech Stack table
- Cost Targets (AI coaching suggestion < $0.03, classification $0.001, deal scoring $0.005)
- MVP Scope (include/exclude)
- Key Docs section
- Architecture Overview (ASCII)
- LangGraph Agents (5): Transcription Agent, Objection Detection Agent, Coaching Agent, Deal Scoring Agent, CRM Sync Agent
- Project Structure (backend + frontend folder trees)
- Design System (same "Euron" design as P1)
- Database Schema summary
- API Endpoints summary
- Key Flows (4)
- Build Order (4 phases)
- Coding Conventions
- Environment Variables
- Development Workflow
- References

### File 7: `docs/PROMPT.md`

Save the full prompt that was used to generate these docs (this prompt).
