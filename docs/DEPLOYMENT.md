# Deployment: DealPulse — Real-Time AI Sales Intelligence Engine

## Overview

Deployment targets **AWS** for compute, storage, networking, and supporting services. The application uses **Supabase** (hosted PostgreSQL + Auth), **Deepgram** (real-time STT), and **OpenAI** (LLM) as external services; credentials are provided via environment variables and AWS Secrets Manager. This document describes the deployment architecture and operational expectations.

---

## Tech Stack Recap

| Component | Choice |
|-----------|--------|
| **Web app** | Next.js (Node.js); Sales Rep + Manager + Admin UI |
| **Backend** | Python FastAPI; containerized (ECS Fargate) |
| **Database** | Supabase (PostgreSQL + pgvector) — external hosted |
| **Cache / Pub-Sub** | Redis — Amazon ElastiCache |
| **AI (STT)** | Deepgram — real-time streaming WebSocket API |
| **AI (LLM)** | OpenAI API — chat completions (GPT-4o, Haiku) |
| **Object storage** | AWS S3 (call recordings, exported reports) |
| **Async jobs** | AWS SQS (post-call analytics, CRM sync, notifications) |
| **Secrets** | AWS Secrets Manager |
| **Observability** | CloudWatch Logs/Metrics + Sentry |
| **DNS** | Route 53 or Cloudflare |
| **TLS** | AWS ACM |

---

## AWS Architecture (Logical)

```
                    ┌──────────────────┐
                    │  Route 53 DNS    │
                    │  dealpulse.      │
                    │  aiwithdhruv.com │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │  AWS ALB          │
                    │  (TLS, WebSocket) │
                    └────────┬─────────┘
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
    ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
    │  Next.js    │  │  FastAPI    │  │  Worker     │
    │  (Vercel)   │  │  API (ECS) │  │  (ECS)      │
    │             │  │  2+ tasks   │  │  1-5 tasks  │
    └─────────────┘  └──────┬──────┘  └──────┬──────┘
                            │                │
              ┌─────────────┼────────────────┼───────┐
              ▼             ▼                ▼       ▼
    ┌──────────────┐ ┌──────────┐ ┌───────────┐ ┌────────┐
    │  Supabase    │ │  Redis   │ │  S3       │ │  SQS   │
    │  (PostgreSQL │ │  (Elasti │ │  (Record- │ │  (Jobs)│
    │   + pgvector │ │   Cache) │ │   ings)   │ │        │
    │   + Auth)    │ │          │ │           │ │        │
    └──────────────┘ └──────────┘ └───────────┘ └────────┘
                            │
              ┌─────────────┼────────────────┐
              ▼             ▼                ▼
    ┌──────────────┐ ┌──────────┐ ┌───────────────┐
    │  Deepgram    │ │  OpenAI  │ │  CRM APIs     │
    │  (STT)       │ │  (LLM)   │ │  (SF/HS/Zoho) │
    └──────────────┘ └──────────┘ └───────────────┘
```

### Compute

- **Frontend (Next.js):** Vercel (primary) or AWS Amplify. Serves all three role-gated views (rep, manager, admin). SSR for dashboard pages, static for marketing pages.
- **Backend API (FastAPI):** ECS Fargate containers. Handles REST endpoints, WebSocket connections for live calls, Deepgram proxy. Auto-scales based on CPU and active WebSocket connections.
- **Workers:** Separate ECS Fargate tasks consuming from SQS. Handle post-call analytics (GPT-4o summarization), CRM sync, recording upload, batch notifications, scheduled analytics aggregation.

### Networking

- **VPC:** Private subnets for backend services and workers; public subnets for ALB. NAT Gateway for outbound internet access from private subnets.
- **ALB:** TLS termination via ACM certificate. Path-based routing: `/api/*` -> FastAPI backend. WebSocket support enabled with sticky sessions (target group stickiness, duration configurable per call length).
- **Security Groups:** ALB accepts 443 inbound from anywhere. Backend accepts 8000 inbound from ALB only. Redis accepts 6379 from backend SG only. No public access to Redis or SQS.

### Data and Caching

- **Supabase (external):** Hosted PostgreSQL. Connection string (with PgBouncer pooler) in Secrets Manager. RLS enforced. Backups per Supabase plan.
- **Redis (ElastiCache):** In VPC private subnet. Uses:
  - Cache: deal scores (TTL 5 min), coaching suggestions (TTL 1h), analytics aggregates (TTL 5 min)
  - Pub/Sub: WebSocket fan-out for live call viewers (channel pattern: `call:{call_id}:events`)
  - Rate limiting counters
- **S3 Buckets:**
  - `dealpulse-recordings-{env}`: Call recordings. Lifecycle: Standard -> Infrequent Access after 90 days -> Glacier after 365 days.
  - `dealpulse-exports-{env}`: Report exports, CSV downloads. Lifecycle: expire after 30 days.
- **SQS Queues:**
  - `dealpulse-post-call-analytics-{env}` + DLQ
  - `dealpulse-crm-sync-{env}` + DLQ
  - `dealpulse-notifications-{env}` + DLQ
  - `dealpulse-recording-upload-{env}` + DLQ

### DNS and TLS

- **Route 53:** `dealpulse.aiwithdhruv.com` -> Vercel (frontend). `api.dealpulse.aiwithdhruv.com` -> ALB (backend).
- **ACM:** Wildcard certificate `*.dealpulse.aiwithdhruv.com` for ALB.

---

## Docker Setup

### Backend Dockerfile

```dockerfile
# Multi-stage build
FROM python:3.11-slim AS base
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ app/
COPY alembic/ alembic/
COPY alembic.ini .

# No secrets in image layers
# Health check
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/v1/health')"

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

### Frontend Dockerfile

```dockerfile
FROM node:20-alpine AS builder
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

FROM node:20-alpine AS runner
WORKDIR /app

ENV NODE_ENV=production

COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static .next/static
COPY --from=builder /app/public public

EXPOSE 3000
CMD ["node", "server.js"]
```

### docker-compose.yml (Local Development)

```yaml
version: '3.8'

services:
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    env_file:
      - ./backend/.env
    volumes:
      - ./backend/app:/app/app
    depends_on:
      - redis
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "3000:3000"
    env_file:
      - ./frontend/.env.local
    volumes:
      - ./frontend:/app
      - /app/node_modules
      - /app/.next
    command: npm run dev

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

volumes:
  redis_data:
```

---

## Environment Variables

### Backend (.env)

```env
# App
APP_ENV=development
APP_PORT=8000
API_BASE_URL=http://localhost:8000
FRONTEND_URL=http://localhost:3000
JWT_SECRET=your-jwt-secret-min-32-chars
CORS_ORIGINS=http://localhost:3000

# Supabase
SUPABASE_URL=https://xxx.supabase.co
SUPABASE_ANON_KEY=eyJ...
SUPABASE_SERVICE_ROLE_KEY=eyJ...
DATABASE_URL=postgresql://postgres:xxx@db.xxx.supabase.co:5432/postgres

# Redis
REDIS_URL=redis://localhost:6379

# Deepgram
DEEPGRAM_API_KEY=dg-xxx

# OpenAI
OPENAI_API_KEY=sk-xxx

# AWS S3
AWS_S3_BUCKET=dealpulse-recordings
AWS_S3_EXPORTS_BUCKET=dealpulse-exports
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=xxx
AWS_REGION=us-east-1

# AWS SQS
SQS_POST_CALL_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/xxx/dealpulse-post-call-analytics
SQS_CRM_SYNC_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/xxx/dealpulse-crm-sync

# Sentry
SENTRY_DSN=https://xxx@sentry.io/xxx

# AI Config (defaults, overridable per-org in DB)
DEFAULT_OBJECTION_CONFIDENCE_THRESHOLD=0.7
DEFAULT_COACHING_MODEL=gpt-4o
DEFAULT_CLASSIFICATION_MODEL=claude-3-haiku-20240307
DEFAULT_SCORING_METHOD=heuristic
```

### Frontend (.env.local)

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
NEXT_PUBLIC_SUPABASE_URL=https://xxx.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=eyJ...
NEXT_PUBLIC_APP_NAME=DealPulse
NEXT_PUBLIC_SENTRY_DSN=https://xxx@sentry.io/xxx
```

---

## CI/CD Pipeline (GitHub Actions)

```yaml
name: CI/CD

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

env:
  ECR_REGISTRY: ${{ secrets.AWS_ACCOUNT_ID }}.dkr.ecr.us-east-1.amazonaws.com
  ECR_REPOSITORY: dealpulse-backend

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install ruff
      - run: cd backend && ruff check .

  test-backend:
    runs-on: ubuntu-latest
    services:
      redis:
        image: redis:7-alpine
        ports: ['6379:6379']
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install -r backend/requirements.txt
      - run: cd backend && pytest --tb=short -q
        env:
          REDIS_URL: redis://localhost:6379
          APP_ENV: test

  test-frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
      - run: cd frontend && npm ci
      - run: cd frontend && npm run lint
      - run: cd frontend && npm test -- --passWithNoTests

  build-and-push:
    needs: [lint, test-backend, test-frontend]
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: us-east-1
      - uses: aws-actions/amazon-ecr-login@v2
      - name: Build and push backend image
        run: |
          docker build -t $ECR_REGISTRY/$ECR_REPOSITORY:${{ github.sha }} backend/
          docker build -t $ECR_REGISTRY/$ECR_REPOSITORY:latest backend/
          docker push $ECR_REGISTRY/$ECR_REPOSITORY:${{ github.sha }}
          docker push $ECR_REGISTRY/$ECR_REPOSITORY:latest

  deploy:
    needs: build-and-push
    runs-on: ubuntu-latest
    environment: production
    steps:
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: us-east-1
      - name: Deploy to ECS
        run: |
          aws ecs update-service \
            --cluster dealpulse-cluster \
            --service dealpulse-api \
            --force-new-deployment
          aws ecs update-service \
            --cluster dealpulse-cluster \
            --service dealpulse-worker \
            --force-new-deployment
      - name: Wait for deployment
        run: |
          aws ecs wait services-stable \
            --cluster dealpulse-cluster \
            --services dealpulse-api dealpulse-worker
```

---

## ECS Fargate Configuration

### Task Definition — Backend API

| Setting | Value |
|---------|-------|
| CPU | 512 (0.5 vCPU) |
| Memory | 1024 MB |
| Port | 8000 |
| Health check | `GET /api/v1/health` (interval 30s, timeout 5s, retries 3) |
| Auto-scaling | Target tracking: CPU 70%, custom metric: active WebSocket connections |
| Min tasks | 2 (high availability) |
| Max tasks | 10 |
| Secrets | From Secrets Manager: SUPABASE_*, OPENAI_API_KEY, DEEPGRAM_API_KEY, JWT_SECRET |

### Task Definition — Worker

| Setting | Value |
|---------|-------|
| CPU | 256 (0.25 vCPU) |
| Memory | 512 MB |
| Port | None (SQS consumer) |
| Auto-scaling | Target tracking: SQS ApproximateNumberOfMessagesVisible |
| Min tasks | 1 |
| Max tasks | 5 |
| Secrets | Same as API task |

### ALB Configuration

| Setting | Value |
|---------|-------|
| Listener | HTTPS (443) -> Target Group (port 8000) |
| HTTP redirect | 80 -> 443 |
| WebSocket | Enabled (sticky sessions, stickiness duration: 3600s) |
| Health check path | `/api/v1/health` |
| Deregistration delay | 120s (allow WebSocket connections to drain) |

---

## Environments

| Environment | Compute | Database | Redis | Notes |
|-------------|---------|----------|-------|-------|
| **Development** | Local Docker | Supabase dev project | Local Redis | Deepgram sandbox, OpenAI dev key |
| **Staging** | ECS (1 task each) | Supabase staging project | ElastiCache (t3.micro) | Full integration tests |
| **Production** | ECS (2+ tasks, auto-scale) | Supabase Pro plan | ElastiCache (r6g.large) | Multi-AZ, alarms, backups |

---

## Monitoring and Health Checks

### Health Endpoints

- `GET /api/v1/health` — Basic (200 if running, used by ALB)
- `GET /api/v1/health/detailed` — Component health: DB, Redis, Deepgram, OpenAI, S3 (admin only)

### CloudWatch Alarms

| Alarm | Threshold | Action |
|-------|-----------|--------|
| API error rate (5xx) | > 5% for 5 min | SNS -> Slack + email |
| API latency (p95) | > 2s for 5 min | SNS -> Slack |
| WebSocket disconnect rate | > 10/min for 3 min | SNS -> email |
| SQS dead-letter queue depth | > 0 | SNS -> Slack (immediate) |
| ECS task unhealthy | Any task failing health check | ECS auto-restart |
| Redis memory usage | > 80% | SNS -> email |
| S3 bucket size | > 100GB | SNS -> email (cost alert) |

### Sentry Integration

- **Backend:** `sentry-sdk[fastapi]` — captures unhandled exceptions, slow transactions, AI service errors
- **Frontend:** `@sentry/nextjs` — captures JS errors, performance traces
- **Custom events:** CRM sync failures, Deepgram stream errors, coaching generation timeouts

### Custom CloudWatch Metrics

- `dealpulse.calls.active` — Current active calls
- `dealpulse.ai.cost_usd` — AI cost per minute (by model)
- `dealpulse.ai.latency_ms` — AI response latency (by operation type)
- `dealpulse.coaching.suggestions_delivered` — Coaching suggestions per minute
- `dealpulse.scoring.calculations` — Deal score calculations per minute

---

## Security and Compliance

- **IAM:** Least-privilege ECS task roles. Backend role: S3 (read/write recordings bucket), SQS (send/receive), Secrets Manager (read), CloudWatch (put metrics/logs). Worker role: same.
- **Network:** Security groups restrict traffic to minimum required. No public access to Redis, SQS, or Supabase. Backend only accessible via ALB.
- **Secrets:** All API keys (Deepgram, OpenAI, Supabase service role, JWT secret) stored in AWS Secrets Manager. CRM credentials encrypted at rest in database. Never in code, Docker layers, or client bundles.
- **PII:** Transcript PII masking (SSN, credit card regex patterns) before storage. Call recordings encrypted at rest (S3 SSE-S3). Presigned URLs expire in 1 hour.
- **Recording consent:** Organization-level setting. Configurable consent text and opt-in/opt-out behavior.
- **Data retention:** Configurable per org (default 365 days for recordings, indefinite for transcripts and analytics). S3 lifecycle policies enforce automatic archival and deletion.

---

## External Dependencies

| Service | Setup Required | Credentials Storage |
|---------|---------------|-------------------|
| **Supabase** | Create project, run migrations, configure connection pooler, enable RLS | Secrets Manager: URL, anon key, service role key |
| **Deepgram** | Create account, generate API key, select Nova-2 model | Secrets Manager: API key |
| **OpenAI** | Create account, generate API key, set usage limits | Secrets Manager: API key |
| **AWS S3** | Create buckets, configure lifecycle policies, set CORS for presigned URLs | IAM role (no explicit keys needed in ECS) |
| **AWS SQS** | Create queues + DLQs, set visibility timeout (5 min for analytics, 2 min for sync) | IAM role |
| **Sentry** | Create project (FastAPI + Next.js), get DSN | Environment variable (not secret) |

---

## Runbook: Common Operations

### Deploy new version
```bash
# Build and push
docker build -t $ECR_REGISTRY/dealpulse-backend:$TAG backend/
docker push $ECR_REGISTRY/dealpulse-backend:$TAG

# Deploy (rolling update)
aws ecs update-service --cluster dealpulse-cluster --service dealpulse-api --force-new-deployment
aws ecs wait services-stable --cluster dealpulse-cluster --services dealpulse-api
```

### Run database migration
```bash
# Via Supabase CLI
cd backend && supabase db push

# Or via Alembic (if using)
cd backend && alembic upgrade head
```

### View logs
```bash
# Backend API logs
aws logs tail /ecs/dealpulse-api --follow

# Worker logs
aws logs tail /ecs/dealpulse-worker --follow
```

### Check SQS dead-letter queue
```bash
aws sqs get-queue-attributes \
  --queue-url $DLQ_URL \
  --attribute-names ApproximateNumberOfMessages
```

### Drain WebSocket connections (before maintenance)
```bash
# Set ALB deregistration delay to 300s, then:
aws ecs update-service --cluster dealpulse-cluster --service dealpulse-api --desired-count 0
# Wait for connections to drain, then redeploy
```

---

## References

- **PRD:** docs/PRD.md
- **Architecture:** docs/ARCHITECTURE.md
- **API:** docs/API_SPEC.md
- **DB schema:** docs/DB_SCHEMA.md
