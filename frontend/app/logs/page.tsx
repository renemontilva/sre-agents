"use client";

import { useState, useMemo } from "react";
import Box from "@mui/material/Box";
import Paper from "@mui/material/Paper";
import Typography from "@mui/material/Typography";
import TextField from "@mui/material/TextField";
import Select from "@mui/material/Select";
import MenuItem from "@mui/material/MenuItem";
import FormControl from "@mui/material/FormControl";
import InputLabel from "@mui/material/InputLabel";
import Chip from "@mui/material/Chip";
import InputAdornment from "@mui/material/InputAdornment";
import SearchIcon from "@mui/icons-material/Search";
import { useTheme } from "@mui/material/styles";
import AppLayout from "@/components/layout/AppLayout";
import { mockLogs } from "@/lib/mock";
import type { LogLevel } from "@/lib/types";

const SERVICES = ["all", ...Array.from(new Set(mockLogs.map((l) => l.service)))];

export default function LogsPage() {
  const theme = useTheme();
  const [search,      setSearch]      = useState("");
  const [levelFilter, setLevelFilter] = useState<LogLevel | "all">("all");
  const [svcFilter,   setSvcFilter]   = useState("all");

  // Debug color adapts to light/dark mode
  const debugColor = theme.palette.mode === "light" ? "#64748b" : "#94a3b8";

  const LEVEL_STYLE: Record<LogLevel, { color: string; bg: string }> = {
    error: { color: "#ef4444", bg: "rgba(239,68,68,0.12)" },
    warn:  { color: "#f59e0b", bg: "rgba(245,158,11,0.12)" },
    info:  { color: "#3b82f6", bg: "rgba(59,130,246,0.12)" },
    debug: { color: debugColor, bg: theme.palette.action.hover },
  };

  const filtered = useMemo(() =>
    mockLogs.filter((l) => {
      if (levelFilter !== "all" && l.level !== levelFilter)   return false;
      if (svcFilter   !== "all" && l.service !== svcFilter)   return false;
      if (search && !l.message.toLowerCase().includes(search.toLowerCase())) return false;
      return true;
    }),
    [levelFilter, svcFilter, search]
  );

  return (
    <AppLayout title="Logs">
      {/* Filters */}
      <Box sx={{ display: "flex", gap: 2, mb: 3, flexWrap: "wrap" }}>
        <TextField
          size="small"
          placeholder="Search logs…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          sx={{ minWidth: { xs: "100%", sm: 240 } }}
          slotProps={{ input: { startAdornment: <InputAdornment position="start"><SearchIcon fontSize="small" /></InputAdornment> } }}
        />

        <FormControl size="small" sx={{ minWidth: { xs: "calc(50% - 8px)", sm: 130 } }}>
          <InputLabel>Level</InputLabel>
          <Select label="Level" value={levelFilter} onChange={(e) => setLevelFilter(e.target.value as any)}>
            {(["all", "error", "warn", "info", "debug"] as const).map((v) => (
              <MenuItem key={v} value={v}>{v}</MenuItem>
            ))}
          </Select>
        </FormControl>

        <FormControl size="small" sx={{ minWidth: { xs: "calc(50% - 8px)", sm: 160 } }}>
          <InputLabel>Service</InputLabel>
          <Select label="Service" value={svcFilter} onChange={(e) => setSvcFilter(e.target.value)}>
            {SERVICES.map((s) => <MenuItem key={s} value={s}>{s}</MenuItem>)}
          </Select>
        </FormControl>

        <Typography variant="caption" color="text.secondary" sx={{ alignSelf: "center", ml: "auto" }}>
          {filtered.length} / {mockLogs.length} entries
        </Typography>
      </Box>

      {/* Log list */}
      <Paper sx={{ overflow: "hidden" }}>
        <Box
          sx={{
            fontFamily: '"JetBrains Mono", "Fira Code", monospace',
            fontSize: "0.75rem",
            lineHeight: 1.7,
            maxHeight: "calc(100vh - 220px)",
            overflowY: "auto",
            overflowX: "auto",
          }}
        >
          {filtered.map((log, i) => {
            const ls = LEVEL_STYLE[log.level];
            return (
              <Box
                key={log.id}
                sx={{
                  display: "flex",
                  gap: 1.5,
                  px: 2,
                  py: 0.6,
                  borderBottom: "1px solid",
                  borderColor: "divider",
                  bgcolor: i % 2 === 0 ? "transparent" : "action.hover",
                  "&:hover": { bgcolor: "action.selected" },
                  alignItems: "baseline",
                  minWidth: 600,
                }}
              >
                {/* Timestamp */}
                <Typography variant="inherit" sx={{ color: "text.disabled", flexShrink: 0, minWidth: 80 }}>
                  {new Date(log.timestamp).toLocaleTimeString()}
                </Typography>

                {/* Level badge */}
                <Box sx={{ flexShrink: 0, minWidth: 46 }}>
                  <Chip label={log.level.toUpperCase()} size="small" sx={{ height: 18, fontSize: "0.6rem", fontWeight: 700, bgcolor: ls.bg, color: ls.color, fontFamily: "inherit" }} />
                </Box>

                {/* Service */}
                <Typography variant="inherit" sx={{ color: "text.secondary", flexShrink: 0, minWidth: 120 }}>
                  {log.service}
                </Typography>

                {/* Message */}
                <Typography variant="inherit" sx={{ color: ls.color, flexGrow: 1, wordBreak: "break-word" }}>
                  {log.message}
                </Typography>

                {/* Trace ID */}
                {log.traceId && (
                  <Typography variant="inherit" sx={{ color: "text.disabled", flexShrink: 0 }}>
                    {log.traceId}
                  </Typography>
                )}
              </Box>
            );
          })}
          {filtered.length === 0 && (
            <Box sx={{ py: 6, textAlign: "center" }}>
              <Typography color="text.secondary">No log entries match filters</Typography>
            </Box>
          )}
        </Box>
      </Paper>
    </AppLayout>
  );
}
