import Link from "next/link";
import Grid from "@mui/material/Grid";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import Paper from "@mui/material/Paper";
import Chip from "@mui/material/Chip";
import Divider from "@mui/material/Divider";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import NotificationsActiveIcon from "@mui/icons-material/NotificationsActive";
import AccountTreeIcon from "@mui/icons-material/AccountTree";
import SummarizeIcon from "@mui/icons-material/Summarize";
import ConfirmationNumberIcon from "@mui/icons-material/ConfirmationNumber";
import ArrowForwardIcon from "@mui/icons-material/ArrowForward";
import AppLayout from "@/components/layout/AppLayout";
import ErrorRateChart from "@/components/dashboard/ErrorRateChart";
import { mockAlerts, mockAgents, mockReports } from "@/lib/mock";
import { severityColor, relativeTime } from "@/lib/utils";

const stats = [
  {
    label: "Active Alerts",
    value: mockAlerts.filter((a) => a.status === "firing").length,
    icon: <NotificationsActiveIcon sx={{ fontSize: 22 }} />,
    color: "#ef4444",
    bg: "rgba(239,68,68,0.10)",
    href: "/alerts",
  },
  {
    label: "Agents Online",
    value: mockAgents.length,
    icon: <AccountTreeIcon sx={{ fontSize: 22 }} />,
    color: "#3b82f6",
    bg: "rgba(59,130,246,0.10)",
    href: "/agents",
  },
  {
    label: "Reports Today",
    value: mockReports.length,
    icon: <SummarizeIcon sx={{ fontSize: 22 }} />,
    color: "#10b981",
    bg: "rgba(16,185,129,0.10)",
    href: "/reports",
  },
  {
    label: "Tickets Created",
    value: mockReports.filter((r) => r.jiraTicket).length,
    icon: <ConfirmationNumberIcon sx={{ fontSize: 22 }} />,
    color: "#f59e0b",
    bg: "rgba(245,158,11,0.10)",
    href: "/reports",
  },
];

const agentStatusColor: Record<string, string> = {
  running: "#10b981",
  error:   "#ef4444",
  idle:    "#94a3b8",
};

export default function DashboardPage() {
  const recent = mockAlerts.slice(0, 5);

  return (
    <AppLayout title="Dashboard">

      {/* ── Stat cards ─────────────────────────────────────────── */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        {stats.map((s) => (
          <Grid item xs={12} sm={6} md={3} key={s.label}>
            <Paper
              component={Link}
              href={s.href}
              sx={{
                p: 3,
                display: "block",
                position: "relative",
                overflow: "hidden",
                textDecoration: "none",
                transition: "transform 0.15s, box-shadow 0.15s",
                "&:hover": { transform: "translateY(-2px)", boxShadow: 2 },
              }}
            >
              {/* Header row */}
              <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", mb: 2 }}>
                <Typography
                  variant="caption"
                  sx={{ fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.07em", color: "text.secondary" }}
                >
                  {s.label}
                </Typography>
                <Box
                  sx={{
                    width: 40, height: 40, borderRadius: 2,
                    bgcolor: s.bg, color: s.color,
                    display: "flex", alignItems: "center", justifyContent: "center",
                    flexShrink: 0,
                  }}
                >
                  {s.icon}
                </Box>
              </Box>

              {/* Value */}
              <Typography variant="h3" sx={{ fontWeight: 800, color: s.color, lineHeight: 1 }}>
                {s.value}
              </Typography>

              {/* Decorative background circle */}
              <Box
                sx={{
                  position: "absolute", bottom: -24, right: -16,
                  width: 96, height: 96, borderRadius: "50%",
                  bgcolor: s.bg, pointerEvents: "none",
                }}
              />
            </Paper>
          </Grid>
        ))}
      </Grid>

      {/* ── Charts + Agent status ───────────────────────────────── */}
      <Grid container spacing={3} sx={{ mb: 4 }}>

        {/* Error rate chart */}
        <Grid item xs={12} md={8}>
          <ErrorRateChart />
        </Grid>

        {/* Agent status panel */}
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 3, height: "100%", display: "flex", flexDirection: "column" }}>
            <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 0.5 }}>
              <Typography variant="subtitle2">Agent Status</Typography>
              <Chip
                label={`${mockAgents.filter(a => a.status === "idle").length} idle`}
                size="small"
                sx={{ height: 20, fontSize: "0.65rem", bgcolor: "action.selected", color: "text.secondary" }}
              />
            </Box>
            <Typography variant="caption" color="text.secondary" sx={{ mb: 2.5, display: "block" }}>
              Pipeline: {mockAgents.length} agents configured
            </Typography>

            <Box sx={{ display: "flex", flexDirection: "column", gap: 0 }}>
              {mockAgents.map((agent, i) => {
                const dotColor = agentStatusColor[agent.status] ?? agentStatusColor.idle;
                return (
                  <Box key={agent.id}>
                    <Box
                      sx={{
                        display: "flex", alignItems: "center", gap: 1.5,
                        py: 1.5, px: 0.5,
                        borderRadius: 1.5,
                        "&:hover": { bgcolor: "action.hover" },
                        transition: "background 0.15s",
                      }}
                    >
                      {/* Status dot */}
                      <Box
                        sx={{
                          width: 10, height: 10, borderRadius: "50%", flexShrink: 0,
                          bgcolor: dotColor,
                          boxShadow: agent.status === "running" ? `0 0 6px ${dotColor}` : "none",
                        }}
                      />
                      {/* Name + runs */}
                      <Box sx={{ flexGrow: 1, minWidth: 0 }}>
                        <Typography variant="body2" sx={{ fontWeight: 500 }} noWrap>
                          {agent.name}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          {agent.runsToday} runs · {relativeTime(agent.lastRun)}
                        </Typography>
                      </Box>
                      {/* Avg duration */}
                      <Typography
                        variant="caption"
                        sx={{ flexShrink: 0, fontWeight: 600, color: dotColor, fontFamily: "monospace" }}
                      >
                        ~{(agent.avgDurationMs / 1000).toFixed(1)}s
                      </Typography>
                    </Box>
                    {i < mockAgents.length - 1 && <Divider sx={{ mx: 0.5 }} />}
                  </Box>
                );
              })}
            </Box>
          </Paper>
        </Grid>
      </Grid>

      {/* ── Recent alerts table ─────────────────────────────────── */}
      <Paper>
        <Box sx={{ px: 3, pt: 3, pb: 2, display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <Box>
            <Typography variant="subtitle2">Recent Alerts</Typography>
            <Typography variant="caption" color="text.secondary">
              Last {recent.length} events across all services
            </Typography>
          </Box>
          <Box
            component={Link}
            href="/alerts"
            sx={{
              display: "flex", alignItems: "center", gap: 0.5,
              fontSize: "0.78rem", fontWeight: 600,
              color: "primary.main", textDecoration: "none",
              "&:hover": { textDecoration: "underline" },
            }}
          >
            View all <ArrowForwardIcon sx={{ fontSize: 15 }} />
          </Box>
        </Box>

        <Box sx={{ overflowX: "auto" }}>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Alert</TableCell>
                <TableCell>Service</TableCell>
                <TableCell>Severity</TableCell>
                <TableCell>Status</TableCell>
                <TableCell>Started</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {recent.map((alert) => {
                const sc = severityColor(alert.severity);
                return (
                  <TableRow
                    key={alert.id}
                    hover
                    sx={{
                      borderLeft: `3px solid ${sc.fg}`,
                      "&:last-child td": { border: 0 },
                    }}
                  >
                    <TableCell sx={{ maxWidth: 340 }}>
                      <Typography variant="body2" noWrap sx={{ fontWeight: 500 }}>{alert.title}</Typography>
                      <Typography variant="caption" color="text.secondary">{alert.id}</Typography>
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2" color="text.secondary">{alert.service}</Typography>
                    </TableCell>
                    <TableCell>
                      <Chip label={alert.severity} size="small" sx={{ bgcolor: sc.bg, color: sc.fg }} />
                    </TableCell>
                    <TableCell>
                      <Chip
                        label={alert.status}
                        size="small"
                        sx={{
                          bgcolor: alert.status === "firing" ? "rgba(239,68,68,0.12)" : "rgba(16,185,129,0.12)",
                          color:   alert.status === "firing" ? "#ef4444" : "#10b981",
                        }}
                      />
                    </TableCell>
                    <TableCell>
                      <Typography variant="caption" color="text.secondary">{relativeTime(alert.startedAt)}</Typography>
                    </TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        </Box>
      </Paper>

    </AppLayout>
  );
}
