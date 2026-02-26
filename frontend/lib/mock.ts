import type {
  Alert,
  Agent,
  InvestigationReport,
  LogEntry,
  MetricPoint,
  SystemHealth,
} from "./types";

// ── System health ──────────────────────────────────────────────────────────────

export const mockHealth: SystemHealth = {
  prometheus: "up",
  loki: "up",
  alertmanager: "up",
  sreAgent: "up",
};

// ── Alerts ─────────────────────────────────────────────────────────────────────

export const mockAlerts: Alert[] = [
  {
    id: "ALERT-20260225-0042",
    title: "High error rate on order-service",
    severity: "high",
    service: "order-service",
    environment: "production",
    status: "firing",
    startedAt: "2026-02-25T21:15:00Z",
    description:
      "Error rate has exceeded 35% (threshold 10%) for the last 2 minutes. P99 latency risen to 850ms.",
    labels: { team: "platform", region: "us-east-1", cluster: "prod-eks-01" },
  },
  {
    id: "ALERT-20260225-0041",
    title: "P99 latency spike on order-service",
    severity: "medium",
    service: "order-service",
    environment: "production",
    status: "firing",
    startedAt: "2026-02-25T21:10:00Z",
    description: "P99 latency is 850ms (threshold 800ms) over the last 5 minutes.",
    labels: { team: "platform", region: "us-east-1" },
  },
  {
    id: "ALERT-20260225-0038",
    title: "Critical error rate on payment-service",
    severity: "critical",
    service: "payment-service",
    environment: "production",
    status: "resolved",
    startedAt: "2026-02-25T18:00:00Z",
    description: "Error rate exceeded 50%. Service was severely degraded.",
    labels: { team: "payments", region: "us-east-1" },
  },
  {
    id: "ALERT-20260225-0035",
    title: "High error rate on inventory-service",
    severity: "high",
    service: "inventory-service",
    environment: "staging",
    status: "resolved",
    startedAt: "2026-02-25T14:30:00Z",
    description: "Error rate exceeded 15% in staging environment.",
    labels: { team: "catalog", region: "us-east-1" },
  },
  {
    id: "ALERT-20260225-0030",
    title: "DB connection timeout on order-service",
    severity: "medium",
    service: "order-service",
    environment: "production",
    status: "resolved",
    startedAt: "2026-02-25T10:00:00Z",
    description: "Database connection pool exhausted — timeouts on all write operations.",
    labels: { team: "platform", db: "postgres-primary" },
  },
];

// ── Agents ─────────────────────────────────────────────────────────────────────

export const mockAgents: Agent[] = [
  {
    id: "orchestrator",
    name: "Orchestrator",
    role: "Coordinates investigation pipeline and synthesises reports",
    status: "idle",
    lastRun: "2026-02-25T21:17:34Z",
    runsToday: 3,
    avgDurationMs: 14200,
    tools: ["metrics_agent", "logs_agent", "deploy_agent"],
  },
  {
    id: "metrics-agent",
    name: "MetricsAgent",
    role: "Queries Prometheus for anomalies and metric spikes",
    status: "idle",
    lastRun: "2026-02-25T21:17:12Z",
    runsToday: 3,
    avgDurationMs: 3800,
    tools: ["query_metrics", "get_metric_anomalies"],
  },
  {
    id: "logs-agent",
    name: "LogsAgent",
    role: "Searches Loki for error patterns and stack traces",
    status: "idle",
    lastRun: "2026-02-25T21:17:18Z",
    runsToday: 3,
    avgDurationMs: 4100,
    tools: ["search_logs", "get_error_patterns"],
  },
  {
    id: "deploy-agent",
    name: "DeployAgent",
    role: "Reviews recent deployments for culprit changes",
    status: "idle",
    lastRun: "2026-02-25T21:17:22Z",
    runsToday: 3,
    avgDurationMs: 2900,
    tools: ["get_recent_deployments", "check_deploy_status"],
  },
  {
    id: "jira-agent",
    name: "JiraAgent",
    role: "Searches and creates Jira incident tickets",
    status: "idle",
    lastRun: "2026-02-25T21:17:35Z",
    runsToday: 2,
    avgDurationMs: 1800,
    tools: ["create_jira_ticket", "search_jira_issues"],
  },
];

// ── Investigation reports ──────────────────────────────────────────────────────

export const mockReports: InvestigationReport[] = [
  {
    id: "RPT-001",
    alertId: "ALERT-20260225-0042",
    service: "order-service",
    environment: "production",
    severity: "high",
    createdAt: "2026-02-25T21:17:34Z",
    confidence: "high",
    rootCauseHypothesis:
      "Deployment v2.4.1 introduced a NullPointerException in OrderService.process() at line 142. The bug causes ~35% of order requests to fail, which cascades into DB connection pool exhaustion and increased p99 latency.",
    recommendedAction:
      "Immediately roll back order-service to v2.4.0. After rollback, investigate the null check on the orderPayload field in PR #883 before re-deploying v2.4.1.",
    policyAction: "auto_remediate",
    jiraTicket: "SRE-4217",
    metrics: {
      summary: "Error rate 35% (baseline 0.3%), p99 latency 850ms (baseline 120ms), request rate stable at 52 req/s.",
      details: [
        "ANOMALY: error_rate spiked 116× at T-18m",
        "ANOMALY: p99 latency spiked 7× at T-18m",
        "CPU: 78% (normal)",
        "Memory: 62% (normal)",
      ],
    },
    logs: {
      summary: "342 error lines in last 30 min. Dominant pattern: NullPointerException in OrderService.",
      details: [
        "#1 (187×): NullPointerException at OrderService.process():142",
        "#2 (94×): DB connection timeout after 5000ms",
        "#3 (61×): External payment-gateway HTTP 503",
      ],
    },
    deploy: {
      summary: "v2.4.1 deployed 18 minutes ago by alice@example.com. Timing correlates exactly with the error spike.",
      details: [
        "v2.4.1 — 18m ago — alice@example.com — PR #883 'Refactor order processing'",
        "v2.4.0 — 3d ago  — bob@example.com   — PR #871 'Add payment retry logic'",
        "Rollout status: 6/10 pods ready, 2 pods in CrashLoopBackOff",
      ],
    },
  },
  {
    id: "RPT-002",
    alertId: "ALERT-20260225-0038",
    service: "payment-service",
    environment: "production",
    severity: "critical",
    createdAt: "2026-02-25T18:05:22Z",
    confidence: "medium",
    rootCauseHypothesis:
      "Upstream payment gateway (Stripe) returned elevated 503 rates. No recent deployment found. Likely an external provider incident.",
    recommendedAction:
      "Monitor Stripe status page. Enable payment retry logic (already in v2.4.0). No rollback needed — issue is external.",
    policyAction: "create_ticket",
    jiraTicket: "SRE-4215",
    metrics: {
      summary: "Error rate peaked at 62%, now recovering. Latency spiked to 2.1s.",
      details: [
        "ANOMALY: error_rate 62% at peak",
        "ANOMALY: p99 latency 2100ms",
        "Alert auto-resolved after 45 minutes",
      ],
    },
    logs: {
      summary: "All errors trace back to external Stripe HTTP 503 responses.",
      details: [
        "#1 (512×): External payment-gateway returned HTTP 503",
        "#2 (48×): Request timeout after 10000ms",
      ],
    },
    deploy: {
      summary: "No deployments in the last 24 hours. External cause suspected.",
      details: ["Last deploy: v1.8.3 — 2d ago — No correlation with alert"],
    },
  },
];

// ── Logs ───────────────────────────────────────────────────────────────────────

export const mockLogs: LogEntry[] = [
  { id: "l1",  timestamp: "2026-02-25T21:18:02Z", level: "error", service: "order-service",   message: "NullPointerException at OrderService.process():142", traceId: "A3F2B1C4" },
  { id: "l2",  timestamp: "2026-02-25T21:17:59Z", level: "error", service: "order-service",   message: "DB connection timeout after 5000ms", traceId: "A3F2B1C4" },
  { id: "l3",  timestamp: "2026-02-25T21:17:57Z", level: "warn",  service: "order-service",   message: "High memory pressure detected (85%)", traceId: undefined },
  { id: "l4",  timestamp: "2026-02-25T21:17:55Z", level: "error", service: "order-service",   message: "External payment-gateway returned HTTP 503", traceId: "D9E8F7A6" },
  { id: "l5",  timestamp: "2026-02-25T21:17:53Z", level: "info",  service: "sre-agent",       message: "Received webhook: 1 firing alert", traceId: undefined },
  { id: "l6",  timestamp: "2026-02-25T21:17:52Z", level: "info",  service: "sre-agent",       message: "Dispatching pipeline for alert ALERT-20260225-0042", traceId: undefined },
  { id: "l7",  timestamp: "2026-02-25T21:17:50Z", level: "error", service: "order-service",   message: "NullPointerException at OrderService.process():142", traceId: "B4C3D2E1" },
  { id: "l8",  timestamp: "2026-02-25T21:17:48Z", level: "info",  service: "sre-agent",       message: "MetricsAgent completed in 3820ms", traceId: undefined },
  { id: "l9",  timestamp: "2026-02-25T21:17:46Z", level: "info",  service: "sre-agent",       message: "LogsAgent completed in 4120ms", traceId: undefined },
  { id: "l10", timestamp: "2026-02-25T21:17:44Z", level: "info",  service: "sre-agent",       message: "DeployAgent completed in 2900ms — culprit: v2.4.1", traceId: undefined },
  { id: "l11", timestamp: "2026-02-25T21:17:43Z", level: "error", service: "order-service",   message: "DB connection timeout after 5000ms", traceId: "C5D4E3F2" },
  { id: "l12", timestamp: "2026-02-25T21:17:41Z", level: "info",  service: "sre-agent",       message: "InvestigationReport synthesised — confidence: high", traceId: undefined },
  { id: "l13", timestamp: "2026-02-25T21:17:40Z", level: "info",  service: "sre-agent",       message: "Decision policy: AUTO_REMEDIATE — rollback v2.4.1", traceId: undefined },
  { id: "l14", timestamp: "2026-02-25T21:17:38Z", level: "info",  service: "sre-agent",       message: "JiraAgent: created ticket SRE-4217", traceId: undefined },
  { id: "l15", timestamp: "2026-02-25T21:17:35Z", level: "debug", service: "order-service",   message: "Processing order ORD-84291 — starting validation", traceId: "E6F5A4B3" },
  { id: "l16", timestamp: "2026-02-25T21:17:33Z", level: "error", service: "order-service",   message: "NullPointerException at OrderService.process():142", traceId: "F7A6B5C4" },
  { id: "l17", timestamp: "2026-02-25T21:17:30Z", level: "warn",  service: "alertmanager",    message: "Alert HighErrorRate routed to sre-agent webhook", traceId: undefined },
  { id: "l18", timestamp: "2026-02-25T21:17:28Z", level: "info",  service: "prometheus",      message: "Alert HighErrorRate fired — error_rate=0.35", traceId: undefined },
];

// ── Metrics (time series for charts) ──────────────────────────────────────────

function generateSeries(
  points: number,
  base: number,
  noise: number,
  spike?: { at: number; value: number }
): MetricPoint[] {
  const now = Date.now();
  return Array.from({ length: points }, (_, i) => {
    const offsetMs = (points - 1 - i) * 60 * 1000;
    const t = new Date(now - offsetMs);
    const time = t.toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit" });
    let value = base + (Math.random() - 0.5) * noise;
    if (spike && i >= spike.at) value = spike.value + (Math.random() - 0.5) * (noise * 0.5);
    return { time, value: Math.max(0, parseFloat(value.toFixed(2))) };
  });
}

export const mockErrorRate: MetricPoint[] = generateSeries(30, 0.5, 0.3, { at: 12, value: 35 });
export const mockLatencyP99: MetricPoint[] = generateSeries(30, 120, 20, { at: 12, value: 840 });
export const mockRequestRate: MetricPoint[] = generateSeries(30, 52, 8);
