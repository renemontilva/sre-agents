"""Unit tests for InvestigationReport and its sub-finding models."""

from models.report import DeployFinding, InvestigationReport, LogsFinding, MetricsFinding


class TestMetricsFinding:
    def test_required_summary(self):
        f = MetricsFinding(summary="High error rate")
        assert f.summary == "High error rate"

    def test_anomalies_default_empty(self):
        f = MetricsFinding(summary="ok")
        assert f.anomalies == []

    def test_affected_metrics_default_empty(self):
        f = MetricsFinding(summary="ok")
        assert f.affected_metrics == []

    def test_raw_default_empty_string(self):
        f = MetricsFinding(summary="ok")
        assert f.raw == ""

    def test_with_anomalies(self):
        f = MetricsFinding(summary="ok", anomalies=["error spike", "latency spike"])
        assert len(f.anomalies) == 2
        assert "error spike" in f.anomalies

    def test_with_affected_metrics(self):
        f = MetricsFinding(summary="ok", affected_metrics=["error_rate", "p99_latency"])
        assert "error_rate" in f.affected_metrics

    def test_raw_stored_verbatim(self):
        raw = "[metrics-stub] service=svc metric=error_rate"
        f = MetricsFinding(summary="ok", raw=raw)
        assert f.raw == raw


class TestLogsFinding:
    def test_required_summary(self):
        f = LogsFinding(summary="NPE found")
        assert f.summary == "NPE found"

    def test_error_patterns_default_empty(self):
        f = LogsFinding(summary="ok")
        assert f.error_patterns == []

    def test_top_errors_default_empty(self):
        f = LogsFinding(summary="ok")
        assert f.top_errors == []

    def test_raw_default_empty_string(self):
        f = LogsFinding(summary="ok")
        assert f.raw == ""

    def test_with_patterns(self):
        f = LogsFinding(
            summary="ok",
            error_patterns=["NullPointerException x45", "DB timeout x20"],
        )
        assert len(f.error_patterns) == 2


class TestDeployFinding:
    def test_required_summary(self):
        f = DeployFinding(summary="v2 deployed 20m ago")
        assert f.summary == "v2 deployed 20m ago"

    def test_likely_culprit_defaults_none(self):
        f = DeployFinding(summary="ok")
        assert f.likely_culprit is None

    def test_likely_culprit_set(self):
        f = DeployFinding(summary="ok", likely_culprit="v2.4.1")
        assert f.likely_culprit == "v2.4.1"

    def test_recent_deployments_default_empty(self):
        f = DeployFinding(summary="ok")
        assert f.recent_deployments == []

    def test_with_deployments(self):
        f = DeployFinding(
            summary="ok",
            recent_deployments=["v2.4.1 by alice", "v2.4.0 by bob"],
        )
        assert len(f.recent_deployments) == 2


class TestInvestigationReport:
    def test_minimal_construction(self):
        r = InvestigationReport(
            alert_id="a1",
            service="svc",
            environment="production",
            severity="critical",
        )
        assert r.alert_id == "a1"
        assert r.service == "svc"
        assert r.environment == "production"
        assert r.severity == "critical"

    def test_default_confidence_is_low(self):
        r = InvestigationReport(
            alert_id="a1", service="s", environment="e", severity="low",
        )
        assert r.confidence == "low"

    def test_default_findings_are_none(self):
        r = InvestigationReport(
            alert_id="a1", service="s", environment="e", severity="low",
        )
        assert r.metrics is None
        assert r.logs is None
        assert r.deploy is None

    def test_default_hypothesis_empty(self):
        r = InvestigationReport(
            alert_id="a1", service="s", environment="e", severity="low",
        )
        assert r.root_cause_hypothesis == ""

    def test_full_construction(self, high_confidence_report):
        r = high_confidence_report
        assert r.confidence == "high"
        assert r.metrics is not None
        assert r.logs is not None
        assert r.deploy is not None

    def test_to_summary_contains_alert_id(self, high_confidence_report):
        s = high_confidence_report.to_summary()
        assert high_confidence_report.alert_id in s

    def test_to_summary_contains_service(self, high_confidence_report):
        s = high_confidence_report.to_summary()
        assert high_confidence_report.service in s

    def test_to_summary_confidence_uppercased(self, high_confidence_report):
        s = high_confidence_report.to_summary()
        assert "HIGH" in s

    def test_to_summary_contains_hypothesis(self, high_confidence_report):
        s = high_confidence_report.to_summary()
        assert high_confidence_report.root_cause_hypothesis in s

    def test_to_summary_contains_recommended_action(self, high_confidence_report):
        s = high_confidence_report.to_summary()
        assert high_confidence_report.recommended_action in s

    def test_to_summary_contains_metrics_summary(self, high_confidence_report):
        s = high_confidence_report.to_summary()
        assert high_confidence_report.metrics.summary in s

    def test_to_summary_contains_logs_summary(self, high_confidence_report):
        s = high_confidence_report.to_summary()
        assert high_confidence_report.logs.summary in s

    def test_to_summary_contains_deploy_summary(self, high_confidence_report):
        s = high_confidence_report.to_summary()
        assert high_confidence_report.deploy.summary in s

    def test_to_summary_shows_no_data_when_metrics_missing(self, low_confidence_report):
        s = low_confidence_report.to_summary()
        assert "No data" in s

    def test_to_summary_shows_unknown_when_hypothesis_missing(self):
        r = InvestigationReport(
            alert_id="a1", service="s", environment="e", severity="low",
        )
        s = r.to_summary()
        assert "Unknown" in s
