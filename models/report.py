from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class MetricsFinding(BaseModel):
    """Findings from the MetricsAgent investigation."""

    summary: str
    anomalies: list[str] = Field(default_factory=list)
    affected_metrics: list[str] = Field(default_factory=list)
    raw: str = ""


class LogsFinding(BaseModel):
    """Findings from the LogsAgent investigation."""

    summary: str
    error_patterns: list[str] = Field(default_factory=list)
    top_errors: list[str] = Field(default_factory=list)
    raw: str = ""


class DeployFinding(BaseModel):
    """Findings from the DeployAgent investigation."""

    summary: str
    recent_deployments: list[str] = Field(default_factory=list)
    likely_culprit: Optional[str] = None
    raw: str = ""


class InvestigationReport(BaseModel):
    """Synthesized investigation report produced by the Orchestrator."""

    alert_id: str
    service: str
    environment: str
    severity: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    metrics: Optional[MetricsFinding] = None
    logs: Optional[LogsFinding] = None
    deploy: Optional[DeployFinding] = None

    root_cause_hypothesis: str = ""
    recommended_action: str = ""
    confidence: str = "low"  # low | medium | high

    def to_summary(self) -> str:
        lines = [
            "=" * 60,
            "INVESTIGATION REPORT",
            "=" * 60,
            f"Alert      : {self.alert_id}",
            f"Service    : {self.service}",
            f"Env        : {self.environment}",
            f"Severity   : {self.severity}",
            f"Created    : {self.created_at.isoformat()}",
            "",
            "--- Metrics ---",
            self.metrics.summary if self.metrics else "No data",
            "",
            "--- Logs ---",
            self.logs.summary if self.logs else "No data",
            "",
            "--- Deployments ---",
            self.deploy.summary if self.deploy else "No data",
            "",
            "--- Root Cause Hypothesis ---",
            self.root_cause_hypothesis or "Unknown",
            "",
            "--- Recommended Action ---",
            self.recommended_action or "Manual review required",
            "",
            f"Confidence : {self.confidence.upper()}",
            "=" * 60,
        ]
        return "\n".join(lines)
