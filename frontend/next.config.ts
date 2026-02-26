import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  // API routes proxy to backend services — configure via env vars
  // PROMETHEUS_URL, LOKI_URL, SRE_AGENT_URL, ALERTMANAGER_URL
};

export default nextConfig;
