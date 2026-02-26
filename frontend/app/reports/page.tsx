"use client";

import { useState } from "react";
import Box from "@mui/material/Box";
import Paper from "@mui/material/Paper";
import Typography from "@mui/material/Typography";
import Chip from "@mui/material/Chip";
import Accordion from "@mui/material/Accordion";
import AccordionSummary from "@mui/material/AccordionSummary";
import AccordionDetails from "@mui/material/AccordionDetails";
import Divider from "@mui/material/Divider";
import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import OpenInNewIcon from "@mui/icons-material/OpenInNew";
import AppLayout from "@/components/layout/AppLayout";
import { mockReports } from "@/lib/mock";
import { severityColor, confidenceColor, relativeTime } from "@/lib/utils";

const POLICY_COLOR: Record<string, { bg: string; fg: string }> = {
  escalate:        { bg: "rgba(239,68,68,0.15)",   fg: "#ef4444" },
  auto_remediate:  { bg: "rgba(245,158,11,0.15)",  fg: "#f59e0b" },
  create_ticket:   { bg: "rgba(59,130,246,0.15)",  fg: "#3b82f6" },
  monitor:         { bg: "rgba(100,116,139,0.12)", fg: "#64748b" },
};

function FindingSection({ title, summary, details }: { title: string; summary: string; details: string[] }) {
  return (
    <Box>
      <Typography variant="caption" color="text.secondary" sx={{ textTransform: "uppercase", letterSpacing: "0.08em", fontWeight: 600 }}>{title}</Typography>
      <Typography variant="body2" sx={{ mt: 0.5, mb: 1 }}>{summary}</Typography>
      {details.map((d) => (
        <Typography key={d} variant="caption" color="text.secondary" sx={{ display: "block", pl: 1, borderLeft: "2px solid", borderColor: "divider", mb: 0.3 }}>{d}</Typography>
      ))}
    </Box>
  );
}

export default function ReportsPage() {
  const [expanded, setExpanded] = useState<string | false>(mockReports[0]?.id ?? false);

  return (
    <AppLayout title="Investigation Reports">
      <Box sx={{ display: "flex", flexDirection: "column", gap: 2 }}>
        {mockReports.map((r) => {
          const sc   = severityColor(r.severity);
          const cc   = confidenceColor(r.confidence);
          const pc   = POLICY_COLOR[r.policyAction] ?? POLICY_COLOR.monitor;
          return (
            <Accordion
              key={r.id}
              expanded={expanded === r.id}
              onChange={(_, open) => setExpanded(open ? r.id : false)}
              sx={{ bgcolor: "background.paper", "&:before": { display: "none" } }}
            >
              <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                <Box sx={{ display: "flex", alignItems: "center", gap: 2, flexWrap: "wrap", width: "100%" }}>
                  <Typography variant="subtitle2" sx={{ mr: "auto" }}>{r.alertId} — {r.service}</Typography>
                  <Chip label={r.severity}       size="small" sx={{ bgcolor: sc.bg, color: sc.fg }} />
                  <Chip label={r.confidence}     size="small" sx={{ bgcolor: cc.bg, color: cc.fg }} />
                  <Chip label={r.policyAction.replace("_", " ")} size="small" sx={{ bgcolor: pc.bg, color: pc.fg }} />
                  {r.jiraTicket && (
                    <Chip label={r.jiraTicket} size="small" icon={<OpenInNewIcon sx={{ fontSize: "12px !important" }} />} variant="outlined" sx={{ fontSize: "0.68rem" }} />
                  )}
                  <Typography variant="caption" color="text.secondary" sx={{ flexShrink: 0 }}>{relativeTime(r.createdAt)}</Typography>
                </Box>
              </AccordionSummary>

              <AccordionDetails sx={{ pt: 0 }}>
                <Divider sx={{ mb: 2 }} />

                {/* Root cause + recommendation */}
                <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr", md: "1fr 1fr" }, gap: 2, mb: 2 }}>
                  <Box>
                    <Typography variant="caption" color="text.secondary" sx={{ textTransform: "uppercase", letterSpacing: "0.08em", fontWeight: 600 }}>Root Cause Hypothesis</Typography>
                    <Typography variant="body2" sx={{ mt: 0.5 }}>{r.rootCauseHypothesis}</Typography>
                  </Box>
                  <Box>
                    <Typography variant="caption" color="text.secondary" sx={{ textTransform: "uppercase", letterSpacing: "0.08em", fontWeight: 600 }}>Recommended Action</Typography>
                    <Typography variant="body2" sx={{ mt: 0.5 }}>{r.recommendedAction}</Typography>
                  </Box>
                </Box>

                <Divider sx={{ mb: 2 }} />

                {/* Findings */}
                <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr", md: "1fr 1fr 1fr" }, gap: 2 }}>
                  <FindingSection title="Metrics" summary={r.metrics.summary} details={r.metrics.details} />
                  <FindingSection title="Logs"    summary={r.logs.summary}    details={r.logs.details} />
                  <FindingSection title="Deploy"  summary={r.deploy.summary}  details={r.deploy.details} />
                </Box>
              </AccordionDetails>
            </Accordion>
          );
        })}
      </Box>
    </AppLayout>
  );
}
