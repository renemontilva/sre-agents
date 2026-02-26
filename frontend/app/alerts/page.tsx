"use client";

import { useState } from "react";
import Box from "@mui/material/Box";
import Paper from "@mui/material/Paper";
import Typography from "@mui/material/Typography";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import Chip from "@mui/material/Chip";
import Button from "@mui/material/Button";
import ToggleButton from "@mui/material/ToggleButton";
import ToggleButtonGroup from "@mui/material/ToggleButtonGroup";
import Drawer from "@mui/material/Drawer";
import Divider from "@mui/material/Divider";
import IconButton from "@mui/material/IconButton";
import CloseIcon from "@mui/icons-material/Close";
import PlayArrowIcon from "@mui/icons-material/PlayArrow";
import AppLayout from "@/components/layout/AppLayout";
import { mockAlerts } from "@/lib/mock";
import { severityColor, relativeTime } from "@/lib/utils";
import type { Alert, AlertStatus, Severity } from "@/lib/types";

export default function AlertsPage() {
  const [statusFilter, setStatusFilter] = useState<AlertStatus | "all">("all");
  const [sevFilter,    setSevFilter]    = useState<Severity   | "all">("all");
  const [selected,     setSelected]     = useState<Alert | null>(null);

  const filtered = mockAlerts.filter((a) => {
    if (statusFilter !== "all" && a.status !== statusFilter) return false;
    if (sevFilter    !== "all" && a.severity !== sevFilter)   return false;
    return true;
  });

  return (
    <AppLayout title="Alerts">
      {/* Controls */}
      <Box sx={{ display: "flex", gap: 2, alignItems: "center", mb: 3, flexWrap: "wrap" }}>
        <ToggleButtonGroup size="small" exclusive value={statusFilter} onChange={(_, v) => v && setStatusFilter(v)}>
          {(["all", "firing", "resolved"] as const).map((v) => (
            <ToggleButton key={v} value={v} sx={{ textTransform: "none", fontSize: "0.78rem", px: 1.5 }}>{v}</ToggleButton>
          ))}
        </ToggleButtonGroup>

        <ToggleButtonGroup size="small" exclusive value={sevFilter} onChange={(_, v) => v && setSevFilter(v)}>
          {(["all", "critical", "high", "medium", "low"] as const).map((v) => (
            <ToggleButton key={v} value={v} sx={{ textTransform: "none", fontSize: "0.78rem", px: 1.5 }}>{v}</ToggleButton>
          ))}
        </ToggleButtonGroup>

        <Box sx={{ ml: "auto" }}>
          <Button variant="contained" size="small" startIcon={<PlayArrowIcon />} onClick={() => alert("POST /webhook/test")}>
            Trigger Test Alert
          </Button>
        </Box>
      </Box>

      {/* Table */}
      <Paper>
        <Box sx={{ overflowX: "auto" }}>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Alert</TableCell>
              <TableCell>Service</TableCell>
              <TableCell>Environment</TableCell>
              <TableCell>Severity</TableCell>
              <TableCell>Status</TableCell>
              <TableCell>Started</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {filtered.map((alert) => {
              const sc = severityColor(alert.severity);
              return (
                <TableRow key={alert.id} hover sx={{ cursor: "pointer" }} onClick={() => setSelected(alert)}>
                  <TableCell sx={{ maxWidth: 360 }}>
                    <Typography variant="body2" noWrap>{alert.title}</Typography>
                    <Typography variant="caption" color="text.secondary">{alert.id}</Typography>
                  </TableCell>
                  <TableCell><Typography variant="body2">{alert.service}</Typography></TableCell>
                  <TableCell><Typography variant="body2">{alert.environment}</Typography></TableCell>
                  <TableCell><Chip label={alert.severity} size="small" sx={{ bgcolor: sc.bg, color: sc.fg }} /></TableCell>
                  <TableCell>
                    <Chip label={alert.status} size="small" sx={{ bgcolor: alert.status === "firing" ? "rgba(239,68,68,0.15)" : "rgba(16,185,129,0.15)", color: alert.status === "firing" ? "#ef4444" : "#10b981" }} />
                  </TableCell>
                  <TableCell><Typography variant="caption" color="text.secondary">{relativeTime(alert.startedAt)}</Typography></TableCell>
                </TableRow>
              );
            })}
            {filtered.length === 0 && (
              <TableRow>
                <TableCell colSpan={6} align="center" sx={{ py: 4 }}>
                  <Typography color="text.secondary">No alerts match filters</Typography>
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
        </Box>
      </Paper>

      {/* Detail drawer */}
      <Drawer anchor="right" open={!!selected} onClose={() => setSelected(null)} PaperProps={{ sx: { width: { xs: "100%", sm: 420 }, p: 3, bgcolor: "background.paper" } }}>
        {selected && (
          <>
            <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", mb: 2 }}>
              <Typography variant="h6" sx={{ fontSize: "1rem", pr: 2 }}>{selected.title}</Typography>
              <IconButton size="small" onClick={() => setSelected(null)}><CloseIcon fontSize="small" /></IconButton>
            </Box>
            <Divider sx={{ mb: 2 }} />

            {[
              ["Alert ID",     selected.id],
              ["Service",      selected.service],
              ["Environment",  selected.environment],
              ["Severity",     selected.severity],
              ["Status",       selected.status],
              ["Started",      relativeTime(selected.startedAt)],
            ].map(([k, v]) => (
              <Box key={k} sx={{ display: "flex", gap: 1, mb: 1 }}>
                <Typography variant="caption" color="text.secondary" sx={{ width: 100, flexShrink: 0 }}>{k}</Typography>
                <Typography variant="caption">{v}</Typography>
              </Box>
            ))}

            <Divider sx={{ my: 2 }} />
            <Typography variant="subtitle2" sx={{ mb: 1 }}>Description</Typography>
            <Typography variant="body2" color="text.secondary">{selected.description}</Typography>

            <Divider sx={{ my: 2 }} />
            <Typography variant="subtitle2" sx={{ mb: 1 }}>Labels</Typography>
            <Box sx={{ display: "flex", flexWrap: "wrap", gap: 0.5 }}>
              {Object.entries(selected.labels).map(([k, v]) => (
                <Chip key={k} label={`${k}=${v}`} size="small" variant="outlined" sx={{ fontSize: "0.68rem" }} />
              ))}
            </Box>
          </>
        )}
      </Drawer>
    </AppLayout>
  );
}
