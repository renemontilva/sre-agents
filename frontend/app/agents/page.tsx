import Grid from "@mui/material/Grid";
import Paper from "@mui/material/Paper";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import Chip from "@mui/material/Chip";
import Divider from "@mui/material/Divider";
import ArrowDownwardIcon from "@mui/icons-material/ArrowDownward";
import AppLayout from "@/components/layout/AppLayout";
import { mockAgents } from "@/lib/mock";
import { relativeTime, formatMs } from "@/lib/utils";

function statusChip(status: string) {
  const map: Record<string, { bg: string; fg: string }> = {
    idle:    { bg: "rgba(100,116,139,0.12)", fg: "#64748b" },
    running: { bg: "rgba(16,185,129,0.15)",  fg: "#10b981" },
    error:   { bg: "rgba(239,68,68,0.15)",   fg: "#ef4444" },
  };
  const c = map[status] ?? map.idle;
  return <Chip label={status} size="small" sx={{ bgcolor: c.bg, color: c.fg }} />;
}

// Pipeline nodes in order
const PIPELINE = ["orchestrator", "metrics-agent", "logs-agent", "deploy-agent", "jira-agent"];
const PIPELINE_LABELS: Record<string, string> = {
  "orchestrator":  "Orchestrator",
  "metrics-agent": "MetricsAgent",
  "logs-agent":    "LogsAgent",
  "deploy-agent":  "DeployAgent",
  "jira-agent":    "JiraAgent",
};

export default function AgentsPage() {
  const orchestrator = mockAgents.find((a) => a.id === "orchestrator")!;
  const subAgents     = mockAgents.filter((a) => a.id !== "orchestrator" && a.id !== "jira-agent");
  const jira          = mockAgents.find((a) => a.id === "jira-agent")!;

  return (
    <AppLayout title="Agents">
      {/* Pipeline diagram */}
      <Paper sx={{ p: 4, mb: 4 }}>
        <Typography variant="subtitle2" sx={{ mb: 3 }}>Pipeline Flow</Typography>

        {/* Alert event → Orchestrator */}
        <Box sx={{ overflowX: "auto" }}>
        <Box sx={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 0, minWidth: 340 }}>
          <Box sx={{ bgcolor: "action.hover", border: "1px solid", borderColor: "divider", borderRadius: 1.5, px: 2.5, py: 1, fontSize: "0.78rem", color: "text.secondary" }}>
            Alert Event
          </Box>
          <ArrowDownwardIcon sx={{ color: "text.disabled", my: 0.5 }} />
          <Box sx={{ bgcolor: "rgba(59,130,246,0.12)", border: "1px solid rgba(59,130,246,0.35)", borderRadius: 1.5, px: 3, py: 1.2, fontSize: "0.875rem", fontWeight: 600, color: "#3b82f6" }}>
            Orchestrator
          </Box>
          {/* Fan-out arrows */}
          <Box sx={{ display: "flex", gap: 4, mt: 0.5, mb: 0.5, position: "relative", px: 4 }}>
            {subAgents.map(() => <ArrowDownwardIcon key={Math.random()} sx={{ color: "text.disabled" }} />)}
          </Box>
          {/* Sub-agents */}
          <Box sx={{ display: "flex", gap: 2, flexWrap: "wrap", justifyContent: "center" }}>
            {subAgents.map((a) => (
              <Box key={a.id} sx={{ bgcolor: "rgba(16,185,129,0.1)", border: "1px solid rgba(16,185,129,0.3)", borderRadius: 1.5, px: 2, py: 1, fontSize: "0.8rem", color: "#10b981", textAlign: "center" }}>
                {PIPELINE_LABELS[a.id]}
              </Box>
            ))}
          </Box>
          {/* Converge arrow → Decision Policy */}
          <ArrowDownwardIcon sx={{ color: "text.disabled", my: 0.5 }} />
          <Box sx={{ bgcolor: "rgba(245,158,11,0.1)", border: "1px solid rgba(245,158,11,0.3)", borderRadius: 1.5, px: 3, py: 1, fontSize: "0.8rem", color: "#d97706", textAlign: "center" }}>
            InvestigationReport → DecisionPolicy
          </Box>
          <ArrowDownwardIcon sx={{ color: "text.disabled", my: 0.5 }} />
          <Box sx={{ bgcolor: "rgba(239,68,68,0.1)", border: "1px solid rgba(239,68,68,0.3)", borderRadius: 1.5, px: 3, py: 1, fontSize: "0.8rem", color: "#ef4444" }}>
            JiraAgent
          </Box>
        </Box>
        </Box>
      </Paper>

      {/* Agent cards */}
      <Grid container spacing={3}>
        {mockAgents.map((agent) => (
          <Grid item xs={12} sm={6} md={4} key={agent.id}>
            <Paper sx={{ p: 3 }}>
              <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", mb: 2 }}>
                <Typography variant="subtitle2">{agent.name}</Typography>
                {statusChip(agent.status)}
              </Box>
              <Typography variant="caption" color="text.secondary" sx={{ display: "block", mb: 2 }}>
                {agent.role}
              </Typography>
              <Divider sx={{ mb: 1.5 }} />
              <Box sx={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 1 }}>
                {[
                  ["Last run",  relativeTime(agent.lastRun)],
                  ["Runs today", agent.runsToday],
                  ["Avg duration", formatMs(agent.avgDurationMs)],
                  ["Tools", agent.tools.length],
                ].map(([k, v]) => (
                  <Box key={String(k)}>
                    <Typography variant="caption" color="text.secondary" sx={{ display: "block" }}>{k}</Typography>
                    <Typography variant="body2" sx={{ fontWeight: 500 }}>{v}</Typography>
                  </Box>
                ))}
              </Box>
              <Divider sx={{ my: 1.5 }} />
              <Box sx={{ display: "flex", flexWrap: "wrap", gap: 0.5 }}>
                {agent.tools.map((t) => (
                  <Chip key={t} label={t} size="small" variant="outlined" sx={{ fontSize: "0.65rem", height: 20 }} />
                ))}
              </Box>
            </Paper>
          </Grid>
        ))}
      </Grid>
    </AppLayout>
  );
}
