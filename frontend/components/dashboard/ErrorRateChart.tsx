"use client";

import Paper from "@mui/material/Paper";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import Chip from "@mui/material/Chip";
import { useTheme } from "@mui/material/styles";
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, Legend,
} from "recharts";
import { mockErrorRate, mockLatencyP99 } from "@/lib/mock";

// Merge both series into one dataset keyed by time
const data = mockErrorRate.map((p, i) => ({
  time:      p.time,
  errorRate: p.value,
  latencyP99: mockLatencyP99[i]?.value ?? 0,
}));

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload?.length) return null;
  return (
    <Box sx={{ bgcolor: "#1e293b", border: "1px solid rgba(255,255,255,0.1)", borderRadius: 1, p: 1.5, fontSize: 12 }}>
      <Typography variant="caption" sx={{ color: "rgba(255,255,255,0.6)" }}>{label}</Typography>
      {payload.map((p: any) => (
        <Box key={p.name} sx={{ color: p.color, mt: 0.5 }}>
          {p.name}: <strong>{p.value}{p.name === "Error Rate %" ? "%" : "ms"}</strong>
        </Box>
      ))}
    </Box>
  );
};

export default function ErrorRateChart() {
  const theme = useTheme();
  const tickFill = theme.palette.text.secondary as string;
  const gridStroke = theme.palette.divider;

  return (
    <Paper sx={{ p: 3 }}>
      <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", mb: 2.5 }}>
        <Box>
          <Typography variant="subtitle2">Error Rate &amp; P99 Latency</Typography>
          <Typography variant="caption" color="text.secondary">Live · last 30 min</Typography>
        </Box>
        <Chip label="Live" size="small" sx={{ height: 20, fontSize: "0.65rem", bgcolor: "rgba(16,185,129,0.12)", color: "#10b981", fontWeight: 700 }} />
      </Box>
      <ResponsiveContainer width="100%" height={220}>
        <AreaChart data={data} margin={{ top: 4, right: 4, left: -16, bottom: 0 }}>
          <defs>
            <linearGradient id="gErr" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%"  stopColor="#ef4444" stopOpacity={0.3} />
              <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
            </linearGradient>
            <linearGradient id="gLat" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%"  stopColor="#f59e0b" stopOpacity={0.25} />
              <stop offset="95%" stopColor="#f59e0b" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
          <XAxis dataKey="time" tick={{ fontSize: 11, fill: tickFill }} tickLine={false} axisLine={false} interval={4} />
          <YAxis yAxisId="left"  tick={{ fontSize: 11, fill: tickFill }} tickLine={false} axisLine={false} />
          <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 11, fill: tickFill }} tickLine={false} axisLine={false} />
          <Tooltip content={<CustomTooltip />} />
          <Legend wrapperStyle={{ fontSize: 12, paddingTop: 8, color: tickFill }} />
          <Area yAxisId="left"  type="monotone" dataKey="errorRate"  name="Error Rate %"  stroke="#ef4444" fill="url(#gErr)" strokeWidth={2} dot={false} />
          <Area yAxisId="right" type="monotone" dataKey="latencyP99" name="P99 Latency ms" stroke="#f59e0b" fill="url(#gLat)" strokeWidth={2} dot={false} />
        </AreaChart>
      </ResponsiveContainer>
    </Paper>
  );
}
