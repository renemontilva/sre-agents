import type { Severity } from "./types";

export function severityColor(s: Severity): { bg: string; fg: string } {
  switch (s) {
    case "critical": return { bg: "rgba(239,68,68,0.15)",   fg: "#ef4444" };
    case "high":     return { bg: "rgba(245,158,11,0.15)",  fg: "#f59e0b" };
    case "medium":   return { bg: "rgba(59,130,246,0.15)",  fg: "#3b82f6" };
    case "low":      return { bg: "rgba(100,116,139,0.12)", fg: "#64748b" };
  }
}

export function confidenceColor(c: string): { bg: string; fg: string } {
  switch (c) {
    case "high":   return { bg: "rgba(16,185,129,0.15)",  fg: "#10b981" };
    case "medium": return { bg: "rgba(245,158,11,0.15)", fg: "#f59e0b" };
    default:       return { bg: "rgba(239,68,68,0.15)",   fg: "#ef4444" };
  }
}

export function relativeTime(iso: string | null): string {
  if (!iso) return "never";
  const delta = Math.floor((Date.now() - new Date(iso).getTime()) / 1000);
  if (delta < 60)   return `${delta}s ago`;
  if (delta < 3600) return `${Math.floor(delta / 60)}m ago`;
  return `${Math.floor(delta / 3600)}h ago`;
}

export function formatMs(ms: number): string {
  return ms >= 1000 ? `${(ms / 1000).toFixed(1)}s` : `${ms}ms`;
}
