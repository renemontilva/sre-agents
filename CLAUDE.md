# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

### Python (uv)
```bash
uv sync                        # Install dependencies
python main.py                 # Run one-shot pipeline with a sample alert
python webhook.py              # Start FastAPI webhook server on $PORT (default 5000)
```

### Docker (full stack)
```bash
docker compose up --build      # Start everything (Prometheus, Loki, Ollama, agent, frontend)
docker logs -f sre-agent       # Stream agent logs
curl -X POST http://localhost:5000/webhook/test   # Fire a synthetic alert through the pipeline
curl http://localhost:8080/break                  # Raise order-service error rate to 80%
curl http://localhost:8080/fix                    # Reset error rate to 1%
```

### Frontend (Next.js)
```bash
cd frontend
npm run dev    # Dev server
npm run lint   # ESLint
npm run build  # Production build
```

There is no automated test suite — manual testing is done via the webhook endpoints above.

## Architecture

### Data flow
```
AlertEvent → Orchestrator → [MetricsAgent, LogsAgent, DeployAgent] (@tool)
           → InvestigationReport → DecisionPolicy → JiraAgent (@tool)
```

1. `webhook.py` receives an Alertmanager POST, converts it to an `AlertEvent`, and dispatches `handle_alert()` in a background thread.
2. `main.py:handle_alert()` calls `run_orchestrator()`, which runs a strands `Agent` that treats the three specialist agents as tools.
3. Each specialist agent (`agents/metrics_agent.py`, `logs_agent.py`, `deploy_agent.py`) instantiates its own inner `Agent` with low-level `@tool` functions from `tools/`.
4. The orchestrator synthesises the findings into a JSON blob that is parsed into `InvestigationReport` (Pydantic).
5. `DecisionPolicy.evaluate()` scores the report and returns one of four actions: `ESCALATE`, `AUTO_REMEDIATE`, `CREATE_TICKET`, `MONITOR`.
6. If a ticket is needed, `jira_agent` (also a `@tool`) deduplicates and creates the Jira issue.

### Key patterns

**Sub-agents as tools** — Every specialist agent is a plain Python function decorated with `@tool`. The orchestrator receives them in its `tools=[...]` list and calls them like any other tool; no custom orchestration code is needed.

**Stub-fallback tools** — Every tool in `tools/` checks for a non-empty URL env var (`PROMETHEUS_URL`, `LOKI_URL`, `JIRA_URL`). If the variable is empty the tool returns realistic hardcoded data, so the full pipeline works without any backend infrastructure.

**LLM routing via `settings.py`** — All agents call `get_model()`, which returns a `LiteLLMModel` based on `APP_ENV`:
- `dev` (default) → `ollama_chat/{OLLAMA_MODEL}` at `OLLAMA_BASE_URL`
- `prod` → `bedrock/{BEDROCK_MODEL_ID}` (AWS credentials required)

**JSON parsing with fallback** — The orchestrator returns JSON (sometimes markdown-wrapped). `run_orchestrator()` strips fences, parses, and constructs `InvestigationReport`. On failure it returns a low-confidence placeholder so the pipeline never hard-crashes.

**Background processing** — The FastAPI webhook returns `{"status": "accepted"}` immediately; the agent pipeline runs in a `threading.Thread`.

### Important files
| File | Role |
|------|------|
| `main.py` | One-shot entry point; `handle_alert()` wires policy + agent calls |
| `webhook.py` | FastAPI server; `POST /webhook/alert`, `POST /webhook/test`, `GET /health` |
| `settings.py` | `get_model()` — single place to change LLM backend |
| `agents/orchestrator.py` | Master agent; system prompt from `skills/orchestrator/SKILL.md`, calls specialist tools + `SHARABLE_SKILL_TOOLS` |
| `skills/loader.py` | `get_system_prompt(skill_name)`, `get_skill_meta(skill_name)` — loads SKILL.md from disk |
| `skills/tools.py` | `SHARABLE_SKILL_TOOLS` — list of @tool functions any agent can attach |
| `models/report.py` | `InvestigationReport`, `MetricsFinding`, `LogsFinding`, `DeployFinding` |
| `models/alert.py` | `AlertEvent`, `AlertSeverity` |
| `policies/decision_policy.py` | 4-rule scorer (severity × confidence → action) |
| `tools/deploy_tools.py` | Stub-only — replace with real CI/CD calls (ArgoCD, etc.) |

### Adding a new specialist agent
1. Create `agents/my_agent.py` with a `@tool` function that instantiates its own `Agent(model=get_model(), ...)`.
2. Add its data-fetching functions to `tools/my_tools.py`.
3. Add `skills/<agent_name>/SKILL.md` with frontmatter (`name`, `description`) and system prompt body; in the agent use `get_system_prompt('<agent_name>')` from `skills.loader`.
4. Import the agent and add it to `tools=[...]` in `agents/orchestrator.py`; update `skills/orchestrator/SKILL.md` to describe when to use the new tool.
