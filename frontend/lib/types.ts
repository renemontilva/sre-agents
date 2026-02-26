export type Severity = "critical" | "high" | "medium" | "low";
export type AlertStatus = "firing" | "resolved";
export type AgentStatus = "idle" | "running" | "error";
export type Confidence = "high" | "medium" | "low";
export type LogLevel = "error" | "warn" | "info" | "debug";
export type PolicyAction = "escalate" | "auto_remediate" | "create_ticket" | "monitor";

export interface Alert {
  id: string;
  title: string;
  severity: Severity;
  service: string;
  environment: string;
  status: AlertStatus;
  startedAt: string;
  description: string;
  labels: Record<string, string>;
}

export interface Agent {
  id: string;
  name: string;
  role: string;
  status: AgentStatus;
  lastRun: string | null;
  runsToday: number;
  avgDurationMs: number;
  tools: string[];
}

export interface Finding {
  summary: string;
  details: string[];
}

export interface InvestigationReport {
  id: string;
  alertId: string;
  service: string;
  environment: string;
  severity: Severity;
  createdAt: string;
  confidence: Confidence;
  rootCauseHypothesis: string;
  recommendedAction: string;
  policyAction: PolicyAction;
  jiraTicket?: string;
  metrics: Finding;
  logs: Finding;
  deploy: Finding;
}

export interface LogEntry {
  id: string;
  timestamp: string;
  level: LogLevel;
  service: string;
  message: string;
  traceId?: string;
}

export interface MetricPoint {
  time: string;
  value: number;
}

export interface SystemHealth {
  prometheus: "up" | "down";
  loki: "up" | "down";
  alertmanager: "up" | "down";
  sreAgent: "up" | "down";
}
