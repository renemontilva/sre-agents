"use client";

import { useState } from "react";
import Grid from "@mui/material/Grid";
import Paper from "@mui/material/Paper";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import ToggleButton from "@mui/material/ToggleButton";
import ToggleButtonGroup from "@mui/material/ToggleButtonGroup";
import Chip from "@mui/material/Chip";
import { useTheme } from "@mui/material/styles";
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer,
} from "recharts";
import AppLayout from "@/components/layout/AppLayout";
import { mockErrorRate, mockLatencyP99, mockRequestRate } from "@/lib/mock";

const TIME_RANGES = ["15m", "1h", "6h", "24h"] as const;

const tip = () => ({
  contentStyle: { backgroundColor: "#1e293b", border: "1px solid rgba(255,255,255,0.08)", borderRadius: 8 },
  labelStyle: { color: "rgba(255,255,255,0.5)", fontSize: 11 },
  itemStyle: { fontSize: 12, color: "rgba(255,255,255,0.9)" },
});

interface ChartCardProps {
  title: string;
  unit: string;
  data: { time: string; value: number }[];
  color: string;
  gradId: string;
  yDomain?: [number, number];
}

function ChartCard({ title, unit, data, color, gradId, yDomain }: ChartCardProps) {
  const theme = useTheme();
  const tickFill = theme.palette.text.secondary as string;
  const gridStroke = theme.palette.divider;
  const axisProps = { tick: { fontSize: 11, fill: tickFill }, tickLine: false as const, axisLine: false as const };

  return (
    <Paper sx={{ p: 2.5, height: "100%" }}>
      <Typography variant="subtitle2" sx={{ mb: 2 }}>{title}</Typography>
      <ResponsiveContainer width="100%" height={220}>
        <AreaChart data={data} margin={{ top: 4, right: 4, left: -16, bottom: 0 }}>
          <defs>
            <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%"  stopColor={color} stopOpacity={0.3} />
              <stop offset="95%" stopColor={color} stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
          <XAxis dataKey="time" {...axisProps} interval={4} />
          <YAxis {...axisProps} domain={yDomain} />
          <Tooltip {...tip()} formatter={(v: number) => [`${v} ${unit}`, ""]} />
          <Area type="monotone" dataKey="value" stroke={color} fill={`url(#${gradId})`} strokeWidth={2} dot={false} />
        </AreaChart>
      </ResponsiveContainer>
    </Paper>
  );
}

const ALERT_RULES = [
  { name: "HighErrorRate",     expr: "error_rate > 10%",  state: "firing",   severity: "high" },
  { name: "HighP99Latency",    expr: "p99 > 800ms",       state: "firing",   severity: "medium" },
  { name: "CriticalErrorRate", expr: "error_rate > 50%",  state: "inactive", severity: "critical" },
  { name: "OrderServiceDown",  expr: "up == 0",           state: "inactive", severity: "critical" },
];

export default function MetricsPage() {
  const [range, setRange] = useState<typeof TIME_RANGES[number]>("15m");

  return (
    <AppLayout title="Metrics">
      {/* Time range selector */}
      <Box sx={{ display: "flex", justifyContent: "flex-end", mb: 2.5 }}>
        <ToggleButtonGroup size="small" exclusive value={range} onChange={(_, v) => v && setRange(v)}>
          {TIME_RANGES.map((r) => (
            <ToggleButton key={r} value={r} sx={{ textTransform: "none", fontSize: "0.78rem", px: 1.5 }}>
              {r}
            </ToggleButton>
          ))}
        </ToggleButtonGroup>
      </Box>

      {/* Summary stat cards — equal flex growth */}
      <Box sx={{ display: "flex", gap: 2, mb: 4, flexWrap: "wrap" }}>
        {[
          { label: "Avg Error Rate",   value: "33.4%",  color: "#ef4444" },
          { label: "Peak Error Rate",  value: "36.1%",  color: "#ef4444" },
          { label: "Avg P99 Latency",  value: "718ms",  color: "#f59e0b" },
          { label: "Peak P99 Latency", value: "878ms",  color: "#f59e0b" },
          { label: "Avg Request Rate", value: "52 r/s", color: "#3b82f6" },
        ].map(({ label, value, color }) => (
          <Paper
            key={label}
            sx={{
              flex: "1 1 0",
              minWidth: 110,
              px: 2,
              py: 1.5,
              textAlign: "center",
            }}
          >
            <Typography variant="h6" sx={{ color }}>{value}</Typography>
            <Typography variant="caption" color="text.secondary">{label}</Typography>
          </Paper>
        ))}
      </Box>

      {/* Charts — 3 columns on md+, 2 on sm, 1 on xs */}
      <Grid container spacing={3} alignItems="stretch">
        <Grid item xs={12} sm={6} md={4}>
          <ChartCard title="Error Rate (%)"      unit="%"   data={mockErrorRate}   color="#ef4444" gradId="gErr2" yDomain={[0, 50]} />
        </Grid>
        <Grid item xs={12} sm={6} md={4}>
          <ChartCard title="P99 Latency (ms)"    unit="ms"  data={mockLatencyP99}  color="#f59e0b" gradId="gLat2" />
        </Grid>
        <Grid item xs={12} sm={6} md={4}>
          <ChartCard title="Request Rate (req/s)" unit="r/s" data={mockRequestRate} color="#3b82f6" gradId="gReq" />
        </Grid>

        {/* Active alert rules — full width below charts */}
        <Grid item xs={12}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="subtitle2" sx={{ mb: 2.5 }}>Active Alert Rules</Typography>
            <Box
              sx={{
                display: "grid",
                gridTemplateColumns: { xs: "1fr", sm: "1fr 1fr", lg: "repeat(4, 1fr)" },
                gap: 1.5,
              }}
            >
              {ALERT_RULES.map((rule) => (
                <Box
                  key={rule.name}
                  sx={{
                    display: "flex",
                    alignItems: "flex-start",
                    gap: 1.5,
                    p: 1.5,
                    borderRadius: 1.5,
                    bgcolor: rule.state === "firing" ? "rgba(239,68,68,0.05)" : "action.hover",
                    border: "1px solid",
                    borderColor: rule.state === "firing" ? "rgba(239,68,68,0.2)" : "divider",
                  }}
                >
                  <Box
                    sx={{
                      mt: 0.4,
                      width: 8,
                      height: 8,
                      borderRadius: "50%",
                      flexShrink: 0,
                      bgcolor: rule.state === "firing" ? "error.main" : "text.disabled",
                      boxShadow: rule.state === "firing" ? "0 0 6px rgba(239,68,68,0.6)" : "none",
                    }}
                  />
                  <Box sx={{ flexGrow: 1, minWidth: 0 }}>
                    <Typography variant="body2" sx={{ fontWeight: 500 }}>{rule.name}</Typography>
                    <Typography variant="caption" color="text.secondary" sx={{ fontFamily: "monospace" }}>
                      {rule.expr}
                    </Typography>
                  </Box>
                  <Chip
                    label={rule.state}
                    size="small"
                    sx={{
                      height: 20,
                      fontSize: "0.65rem",
                      flexShrink: 0,
                      bgcolor: rule.state === "firing" ? "rgba(239,68,68,0.12)" : "action.selected",
                      color: rule.state === "firing" ? "error.main" : "text.secondary",
                      border: "1px solid",
                      borderColor: rule.state === "firing" ? "rgba(239,68,68,0.3)" : "divider",
                    }}
                  />
                </Box>
              ))}
            </Box>
          </Paper>
        </Grid>
      </Grid>
    </AppLayout>
  );
}
