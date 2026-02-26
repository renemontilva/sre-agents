"use client";

import AppBar from "@mui/material/AppBar";
import Box from "@mui/material/Box";
import Toolbar from "@mui/material/Toolbar";
import Typography from "@mui/material/Typography";
import Chip from "@mui/material/Chip";
import Tooltip from "@mui/material/Tooltip";
import IconButton from "@mui/material/IconButton";
import MenuIcon from "@mui/icons-material/Menu";
import Brightness4Icon from "@mui/icons-material/Brightness4";
import Brightness7Icon from "@mui/icons-material/Brightness7";
import { SIDEBAR_WIDTH } from "./Sidebar";
import { mockHealth } from "@/lib/mock";
import { useThemeMode } from "@/components/ThemeRegistry";

const services = [
  { label: "Prometheus",   key: "prometheus" },
  { label: "Loki",         key: "loki" },
  { label: "Alertmanager", key: "alertmanager" },
  { label: "SRE Agent",    key: "sreAgent" },
] as const;

interface TopBarProps {
  title: string;
  onMenuClick?: () => void;
}

export default function TopBar({ title, onMenuClick }: TopBarProps) {
  const { mode, toggleMode } = useThemeMode();

  return (
    <AppBar
      position="fixed"
      elevation={0}
      sx={{
        width: { xs: "100%", md: `calc(100% - ${SIDEBAR_WIDTH}px)` },
        ml: { xs: 0, md: `${SIDEBAR_WIDTH}px` },
        bgcolor: "background.default",
        borderBottom: "1px solid",
        borderColor: "divider",
      }}
    >
      <Toolbar sx={{ minHeight: "56px !important", gap: 1 }}>
        {/* Hamburger – visible only on mobile */}
        <IconButton
          edge="start"
          onClick={onMenuClick}
          sx={{ display: { md: "none" }, mr: 0.5, color: "text.primary" }}
          size="small"
        >
          <MenuIcon />
        </IconButton>

        <Typography variant="h6" sx={{ flexGrow: 1, fontSize: "1rem", color: "text.primary" }}>
          {title}
        </Typography>

        {/* Service health indicators — hidden on mobile */}
        <Box sx={{ display: { xs: "none", sm: "flex" }, gap: 0.75, alignItems: "center" }}>
          {services.map(({ label, key }) => {
            const up = mockHealth[key] === "up";
            return (
              <Tooltip key={key} title={`${label}: ${mockHealth[key]}`}>
                <Chip
                  size="small"
                  label={label}
                  sx={{
                    height: 22,
                    fontSize: "0.68rem",
                    bgcolor: up ? "rgba(16,185,129,0.12)" : "rgba(239,68,68,0.12)",
                    color:   up ? "success.main"          : "error.main",
                    border:  "1px solid",
                    borderColor: up ? "rgba(16,185,129,0.3)" : "rgba(239,68,68,0.3)",
                  }}
                />
              </Tooltip>
            );
          })}
        </Box>

        {/* Dark / light toggle — always visible */}
        <Tooltip title={mode === "dark" ? "Switch to light mode" : "Switch to dark mode"}>
          <IconButton onClick={toggleMode} size="small" sx={{ color: "text.secondary", ml: 0.5 }}>
            {mode === "dark" ? <Brightness7Icon fontSize="small" /> : <Brightness4Icon fontSize="small" />}
          </IconButton>
        </Tooltip>
      </Toolbar>
    </AppBar>
  );
}
