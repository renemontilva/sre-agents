from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class AlertSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class AlertEvent(BaseModel):
    """Represents an incoming alert event from monitoring systems."""

    alert_id: str = Field(description="Unique identifier for this alert")
    title: str = Field(description="Short human-readable alert title")
    severity: AlertSeverity = Field(description="Alert severity level")
    service: str = Field(description="Affected service or component name")
    environment: str = Field(default="production", description="Deployment environment")
    description: str = Field(description="Detailed alert description")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    labels: dict[str, str] = Field(
        default_factory=dict, description="Key-value metadata labels"
    )
    source: str = Field(default="prometheus", description="Alerting system source")

    def to_context_string(self) -> str:
        """Serialize the alert into a prompt-friendly string for agents."""
        lines = [
            f"ALERT EVENT",
            f"  ID       : {self.alert_id}",
            f"  Title    : {self.title}",
            f"  Severity : {self.severity.value.upper()}",
            f"  Service  : {self.service}",
            f"  Env      : {self.environment}",
            f"  Source   : {self.source}",
            f"  Time     : {self.timestamp.isoformat()}",
            f"  Details  : {self.description}",
        ]
        if self.labels:
            label_str = ", ".join(f"{k}={v}" for k, v in self.labels.items())
            lines.append(f"  Labels   : {label_str}")
        return "\n".join(lines)
