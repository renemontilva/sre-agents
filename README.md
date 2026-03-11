# SRE Multi-Agent System

An autonomous incident investigation and remediation pipeline built with [strands-agents](https://strandsagents.com) and [LiteLLM](https://docs.litellm.ai/docs/). When Prometheus fires an alert, the system investigates it automatically — querying metrics, logs, and recent deployments — then decides whether to escalate, roll back a deployment, open a Jira ticket, or simply monitor.

**Local development** runs against a local [Ollama](https://ollama.com) model with no cloud dependencies. **Production** routes to AWS Bedrock. Switching between them is a single environment variable.

---

## Table of Contents

- [How It Works](#how-it-works)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Quick Start — Dev (Ollama)](#quick-start--dev-ollama)
- [Quick Start — Prod (AWS Bedrock)](#quick-start--prod-aws-bedrock)
- [Docker Services](#docker-services)
- [Environment Variables](#environment-variables)
- [Alert Rules](#alert-rules)
- [Decision Policy](#decision-policy)
- [Webhook API](#webhook-api)
- [order-service Test Endpoints](#order-service-test-endpoints)
- [Connecting Real Backends](#connecting-real-backends)
- [Extending the System](#extending-the-system)
- [Troubleshooting](#troubleshooting)

---

## How It Works

```mermaid
flowchart TD
    P[Prometheus] -->|fires alert| AM[Alertmanager]
    AM -->|POST /webhook/alert| W[SRE Agent<br/>webhook]

    W --> O[Orchestrator]

    O -->|tool call| MA["MetricsAgent (@tool)"]
    O -->|tool call| LA["LogsAgent (@tool)"]
    O -->|tool call| DA["DeployAgent (@tool)"]

    MA --> IR[InvestigationReport]
    LA --> IR
    DA --> IR

    IR --> DP[DecisionPolicy]

    DP -->|critical + high confidence| ESC[ESCALATE<br/>P1 Jira + page mgmt]
    DP -->|deploy culprit found| REM[AUTO_REMEDIATE<br/>rollback + Jira]
    DP -->|severity ≥ medium| TKT[CREATE_TICKET<br/>Jira ticket]
    DP -->|low severity/confidence| MON[MONITOR<br/>no action]

    ESC --> JA["JiraAgent (@tool)"]
    REM --> JA
    TKT --> JA
```

### Pipeline stages

| Stage | What happens |
|---|---|
| **1 — Receive** | Alertmanager sends a webhook to `POST /webhook/alert`. The server accepts it immediately and processes in the background. |
| **2 — Investigate** | The Orchestrator calls three specialist sub-agents. Each agent queries its data source (Prometheus, Loki, deployment system) and returns a structured finding. |
| **3 — Synthesise** | The Orchestrator combines all three findings into an `InvestigationReport` containing a root-cause hypothesis, recommended action, and confidence level. |
| **4 — Decide** | `DecisionPolicy` scores the report against severity × confidence rules and picks one of four actions. |
| **5 — Act** | If the action requires a ticket, `JiraAgent` checks for duplicates and creates a structured incident ticket. |

### Sub-agents as tools

Each specialist agent is a regular Python function decorated with `@tool`. The Orchestrator receives them as part of its tool list and calls them like any other function — no special orchestration code required.

```python
@tool
def metrics_agent(service: str, environment: str, alert_description: str) -> str:
    agent = Agent(model=get_model(), system_prompt=METRICS_SYSTEM_PROMPT,
                  tools=[query_metrics, get_metric_anomalies])
    return str(agent(prompt))
```

### LLM routing

All agents share a single `get_model()` call defined in `settings.py`. It reads `APP_ENV` at startup and returns the appropriate [LiteLLM](https://docs.litellm.ai/docs/) model. LiteLLM handles the protocol differences between Ollama and Bedrock transparently.

```
APP_ENV=dev  →  LiteLLMModel(ollama_chat/llama3.1, api_base=http://ollama:11434)
APP_ENV=prod →  LiteLLMModel(bedrock/us.anthropic.claude-3-5-sonnet-20241022-v2:0)
```

---

## Project Structure

```
sre/
├── main.py                     # One-shot entrypoint: handle_alert(AlertEvent)
├── webhook.py                  # FastAPI server — Alertmanager webhook receiver
├── settings.py                 # LLM model factory (Ollama dev / Bedrock prod)
├── docker-compose.yml          # Full stack: observability + Ollama + agent
├── Dockerfile                  # sre-agent container image
├── pyproject.toml
├── .env.example
│
├── agents/
│   ├── orchestrator.py         # Master agent — delegates to sub-agents and synthesises report
│   ├── metrics_agent.py        # @tool — queries Prometheus, detects anomalies
│   ├── logs_agent.py           # @tool — searches Loki, extracts error patterns
│   ├── deploy_agent.py         # @tool — reviews deployments, identifies culprit
│   └── jira_agent.py           # @tool — deduplicates and creates Jira tickets
│
├── models/
│   ├── alert.py                # AlertEvent, AlertSeverity (Pydantic)
│   └── report.py               # InvestigationReport, MetricsFinding, LogsFinding, DeployFinding
│
├── policies/
│   └── decision_policy.py      # Rule-based action selector (4 outcomes)
│
├── tools/                      # Low-level @tool functions called by sub-agents
│   ├── metrics_tools.py        # Prometheus HTTP API  (+ stub fallback)
│   ├── logs_tools.py           # Loki LogQL API       (+ stub fallback)
│   ├── deploy_tools.py         # Deployment system    (stub — replace with real calls)
│   └── jira_tools.py           # Jira REST API v2     (+ stub fallback)
│
├── config/
│   ├── prometheus/             # Scrape config + alert rules
│   ├── alertmanager/           # Routes all alerts → sre-agent webhook
│   ├── loki/                   # Log storage config
│   ├── promtail/               # Ships Docker container logs to Loki
│   ├── grafana/                # Auto-provisions Prometheus + Loki datasources
│   └── wiremock/mappings/      # Jira API stub responses (search + create)
│
├── services/
│   └── order-service/          # Intentionally buggy Flask app (generates real alerts)
│
└── frontend/                   # Next.js dashboard
```

---

## Prerequisites

| Requirement | Notes |
|---|---|
| Docker + Docker Compose v2 | Required for the full stack |
| Python ≥ 3.12 + `uv` | Only needed for running locally without Docker |
| AWS account with Bedrock access | Production only — Claude 3.5 Sonnet must be enabled in your region |

No Ollama installation is needed locally — Docker Compose manages it automatically.

---

## Quick Start — Dev (Ollama)

The default configuration uses a local Ollama model. No AWS account or API keys required.

```bash
# 1. Clone and enter the project
git clone <repo-url>
cd sre

# 2. Copy the environment file (defaults are ready for dev)
cp .env.example .env

# 3. Start everything
docker compose up --build
```

On first start, the `ollama-pull` service downloads `llama3.1` (~4 GB). This only happens once — the model is cached in the `ollama-data` Docker volume and subsequent starts are instant.

Once all services are up, send a test alert:

```bash
# Fires a synthetic alert through the full pipeline
curl -X POST http://localhost:5000/webhook/test

# Watch the agent process it
docker logs -f sre-agent
```

To trigger a real Prometheus alert from the order-service:

```bash
# Raises the error rate to 80% — Prometheus fires HighErrorRate in ~1 minute
curl http://localhost:8080/break

# Recover the service
curl http://localhost:8080/fix
```

### GPU acceleration (optional)

If you have an NVIDIA GPU, uncomment the `deploy` block in `docker-compose.yml` under the `ollama` service. This requires the [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html).

```yaml
# docker-compose.yml — ollama service
deploy:
  resources:
    reservations:
      devices:
        - driver: nvidia
          count: all
          capabilities: [gpu]
```

---

## Quick Start — Prod (AWS Bedrock)

```bash
# .env
APP_ENV=prod
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your-key-id
AWS_SECRET_ACCESS_KEY=your-secret
# Optional — defaults to Claude 3.5 Sonnet:
# BEDROCK_MODEL_ID=us.anthropic.claude-3-5-sonnet-20241022-v2:0
```

Then start as usual:

```bash
docker compose up --build
```

The `ollama` and `ollama-pull` services still start but are unused when `APP_ENV=prod`. If you want to skip them entirely, run with a profile or comment them out.

If you rely on an IAM role or a mounted `~/.aws` directory, leave the key variables empty — credentials are picked up automatically.

### Running locally without Docker (prod)

```bash
uv sync
export APP_ENV=prod
export AWS_REGION=us-east-1
export AWS_ACCESS_KEY_ID=...
export AWS_SECRET_ACCESS_KEY=...
python main.py
```

---

## Docker Services

| Container | Port | Purpose |
|---|---|---|
| `order-service` | `8080` | Intentionally buggy Flask app — source of alerts, metrics, and logs |
| `prometheus` | `9090` | Scrapes metrics every 5 s, evaluates alert rules |
| `alertmanager` | `9093` | Routes fired alerts to `sre-agent` webhook |
| `loki` | `3100` | Log aggregation backend |
| `promtail` | — | Ships Docker container logs to Loki |
| `grafana` | `3000` | Dashboards — Prometheus + Loki pre-wired (`admin`/`admin`) |
| `mcp-grafana` | `8000` | MCP server for Grafana — dashboards, Loki, Prometheus, alerts |
| `jira-mock` | `8090` | WireMock stub of the Jira REST API |
| `ollama` | `11434` | Local LLM server — pulls `llama3.1` automatically on first start |
| `sre-agent` | `5000` | FastAPI webhook receiver + full agent pipeline |
| `frontend` | `3001` | Next.js dashboard |

**UI access:**

| Service | URL |
|---|---|
| Grafana | http://localhost:3000 — `admin` / `admin` |
| Prometheus | http://localhost:9090 |
| Grafana MCP | http://localhost:8000 (SSE: `/sse`, health: `/healthz`) — [grafana/mcp-grafana](https://github.com/grafana/mcp-grafana) |
| Alertmanager | http://localhost:9093 |
| WireMock admin | http://localhost:8090/__admin/mappings |
| SRE Agent | http://localhost:5000 |
| Frontend | http://localhost:3001 |

---

## Environment Variables

Copy `.env.example` to `.env` and edit as needed.

### LLM backend

| Variable | Default | Description |
|---|---|---|
| `APP_ENV` | `dev` | `dev` → Ollama, `prod` → Bedrock |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API endpoint |
| `OLLAMA_MODEL` | `llama3.1` | Model name — must support tool calling |
| `BEDROCK_MODEL_ID` | `us.anthropic.claude-3-5-sonnet-20241022-v2:0` | Bedrock model ID |

### AWS (prod only)

| Variable | Default | Description |
|---|---|---|
| `AWS_REGION` | `us-east-1` | AWS region for Bedrock |
| `AWS_ACCESS_KEY_ID` | — | Leave blank to use an IAM role or `~/.aws` |
| `AWS_SECRET_ACCESS_KEY` | — | Leave blank to use an IAM role or `~/.aws` |
| `AWS_SESSION_TOKEN` | — | Required only for temporary STS credentials |

### Backend services

| Variable | Default | Description |
|---|---|---|
| `PROMETHEUS_URL` | `""` (stub) | Prometheus base URL |
| `LOKI_URL` | `""` (stub) | Loki base URL |
| `JIRA_URL` | `""` (stub) | Jira or WireMock base URL |
| `JIRA_USER` | `sre-agent` | Jira username / email for Basic Auth |
| `JIRA_TOKEN` | `simulated-token` | Jira API token |
| `JIRA_PROJECT_KEY` | `SRE` | Default Jira project key |

### Other

| Variable | Default | Description |
|---|---|---|
| `PORT` | `5000` | Webhook server port |
| `ERROR_RATE` | `0.35` | Fraction of order-service requests that return HTTP 500 |
| `LATENCY_MS` | `250` | Extra latency added to each order-service request (ms) |

> **Stub mode:** When `PROMETHEUS_URL`, `LOKI_URL`, or `JIRA_URL` are empty, the corresponding tool returns realistic pre-canned data. The full agent pipeline works out of the box without any backend infrastructure.

---

## Alert Rules

Defined in `config/prometheus/alerts/sre_alerts.yml`.

| Alert | Condition | Fires after | Severity |
|---|---|---|---|
| `HighErrorRate` | Error rate > 10 % for 2 m | 1 m | `high` |
| `CriticalErrorRate` | Error rate > 50 % for 2 m | 30 s | `critical` |
| `HighP99Latency` | p99 latency > 800 ms for 5 m | 2 m | `medium` |
| `OrderServiceDown` | Scrape target unreachable | 30 s | `critical` |

All alerts carry `service`, `environment`, and `team` labels which are forwarded into the `AlertEvent` and used in Jira ticket descriptions.

---

## Decision Policy

`DecisionPolicy` in `policies/decision_policy.py` scores each `InvestigationReport` and returns a `DecisionOutcome`. Rules are plain Python — easy to read, test, and change.

**Scoring:**

| Dimension | Score |
|---|---|
| Severity: `low` / `medium` / `high` / `critical` | 1 / 2 / 3 / 4 |
| Confidence: `low` / `medium` / `high` | 1 / 2 / 3 |

**Rules (first match wins):**

| # | Condition | Action | Jira priority | Notify on-call |
|---|---|---|---|---|
| 1 | `critical` severity + `high` confidence | `ESCALATE` | Critical (P1) | Yes |
| 2 | Deployment culprit found + severity ≥ `high` + confidence ≥ `medium` | `AUTO_REMEDIATE` | High | Yes |
| 3 | Severity ≥ `medium` | `CREATE_TICKET` | Medium or High | If severity ≥ `high` |
| 4 | Everything else | `MONITOR` | — | No |

---

## Webhook API

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Liveness probe → `{"status": "ok"}` |
| `POST` | `/webhook/alert` | Alertmanager v4 webhook payload |
| `POST` | `/webhook/test` | Fire a synthetic alert through the full pipeline |

Alerts are processed asynchronously in a background thread. Every webhook call returns `{"status": "accepted"}` immediately.

### Send a manual alert

```bash
curl -X POST http://localhost:5000/webhook/alert \
  -H 'Content-Type: application/json' \
  -d '{
    "version": "4",
    "status": "firing",
    "alerts": [{
      "status": "firing",
      "labels": {
        "alertname": "HighErrorRate",
        "severity": "high",
        "service": "order-service",
        "environment": "production"
      },
      "annotations": {
        "summary": "High error rate on order-service",
        "description": "Error rate is 35% over the last 2 minutes."
      },
      "fingerprint": "abc123"
    }]
  }'
```

---

## order-service Test Endpoints

The simulated `order-service` (port `8080`) includes control endpoints for testing different failure scenarios without waiting for Prometheus.

| Endpoint | Effect |
|---|---|
| `GET /health` | Returns current `error_rate` and status |
| `GET /metrics` | Prometheus scrape endpoint |
| `GET /order` | Simulated order request — may return HTTP 500 |
| `GET /break` | Sets error rate to **80 %** — triggers `HighErrorRate` in ~1 min |
| `GET /fix` | Sets error rate to **1 %** — resolves the alert |
| `GET /set-error-rate?rate=0.5` | Sets error rate to any value between 0.0 and 1.0 |

---

## Connecting Real Backends

All tools check for a non-empty URL environment variable. Set the variable and the tool automatically switches from stubs to live calls — no code changes needed.

### Prometheus

```bash
PROMETHEUS_URL=https://prometheus.your-company.com
```

`tools/metrics_tools.py` queries `/api/v1/query` and `/api/v1/query_range`. Adjust the PromQL expressions to match your metric names.

### Loki

```bash
LOKI_URL=https://loki.your-company.com
```

`tools/logs_tools.py` queries `/loki/api/v1/query_range` with LogQL. Update the label selectors (`{app="<service>"}`) to match your log labels.

### Jira

```bash
JIRA_URL=https://your-org.atlassian.net
JIRA_USER=your-email@company.com
JIRA_TOKEN=your-atlassian-api-token
JIRA_PROJECT_KEY=OPS
```

Generate an API token at [id.atlassian.com](https://id.atlassian.com/manage-profile/security/api-tokens). The tools use Jira REST API v2 with Basic Auth.

### Deployments

`tools/deploy_tools.py` is currently stub-only. Replace the function bodies with calls to your deployment system:

```python
# Example: ArgoCD REST API
resp = requests.get(
    f"{ARGOCD_URL}/api/v1/applications/{service}/resource-tree",
    headers={"Authorization": f"Bearer {ARGOCD_TOKEN}"},
)
```

---

## Extending the System

### Add a new specialist agent

1. Create `agents/my_agent.py` with a `@tool`-decorated function that instantiates an `Agent(model=get_model(), ...)` internally.
2. Add its low-level data tools to `tools/my_tools.py`.
3. Import the agent and add it to the `tools=[...]` list in `agents/orchestrator.py`.
4. Update `ORCHESTRATOR_SYSTEM_PROMPT` to describe when to call it.

### Customise the decision policy

Edit `policies/decision_policy.py`. Rules are plain `if` statements — add conditions, adjust thresholds, or swap in a scoring model:

```python
# Example: escalate immediately for database services
if "db" in report.service and sev_score >= 3:
    return DecisionOutcome(action=PolicyAction.ESCALATE, ...)
```

### Use a different Ollama model

Pull any tool-capable model and update `OLLAMA_MODEL`:

```bash
docker exec ollama ollama pull qwen2.5:7b
# .env
OLLAMA_MODEL=qwen2.5:7b
```

Good choices for tool calling: `llama3.1`, `llama3.2`, `qwen2.5`, `mistral-nemo`.

### Connect a different alert source

Any system that can make an HTTP call works — PagerDuty, Grafana, Datadog, AWS SNS. Parse the incoming payload and construct an `AlertEvent`, then call `handle_alert(event)`.

---

## Troubleshooting

**Ollama model is not downloaded yet**

On first start, the `ollama` container pulls `llama3.1` automatically. This can take a few minutes. The `sre-agent` will not start until the model is ready. Check progress with:
```bash
docker logs -f ollama
```

**Agent returns stub data even with Docker running**

Verify the environment variables are set inside the container:
```bash
docker exec sre-agent env | grep -E "PROMETHEUS|LOKI|JIRA|APP_ENV"
```

**Prometheus alerts never fire**

- Check all scrape targets are UP: http://localhost:9090/targets
- Verify alert rules loaded: http://localhost:9090/rules
- Force a high error rate immediately: `curl http://localhost:8080/break`

**Loki returns no logs**

- Check Promtail is running: `docker logs promtail`
- Verify Loki is ready: `curl http://localhost:3100/ready`

**Jira stub not matching requests**

- Browse registered stubs: http://localhost:8090/__admin/mappings
- Check the request log: http://localhost:8090/__admin/requests

**Bedrock authentication error**

- Confirm `~/.aws/credentials` exists or that the key variables are set.
- Verify Claude 3.5 Sonnet is enabled for your region in the AWS console.
- Test access: `aws bedrock list-foundation-models --region us-east-1`
