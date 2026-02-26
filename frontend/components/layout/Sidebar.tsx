"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import Box from "@mui/material/Box";
import Drawer from "@mui/material/Drawer";
import List from "@mui/material/List";
import ListItem from "@mui/material/ListItem";
import ListItemButton from "@mui/material/ListItemButton";
import ListItemIcon from "@mui/material/ListItemIcon";
import ListItemText from "@mui/material/ListItemText";
import Typography from "@mui/material/Typography";
import Divider from "@mui/material/Divider";
import useMediaQuery from "@mui/material/useMediaQuery";
import { useTheme } from "@mui/material/styles";
import DashboardIcon from "@mui/icons-material/Dashboard";
import NotificationsActiveIcon from "@mui/icons-material/NotificationsActive";
import AccountTreeIcon from "@mui/icons-material/AccountTree";
import SummarizeIcon from "@mui/icons-material/Summarize";
import ListAltIcon from "@mui/icons-material/ListAlt";
import BarChartIcon from "@mui/icons-material/BarChart";
import SmartToyIcon from "@mui/icons-material/SmartToy";

export const SIDEBAR_WIDTH = 220;

const NAV = [
  { label: "Dashboard",  href: "/",         icon: <DashboardIcon fontSize="small" /> },
  { label: "Alerts",     href: "/alerts",   icon: <NotificationsActiveIcon fontSize="small" /> },
  { label: "Agents",     href: "/agents",   icon: <AccountTreeIcon fontSize="small" /> },
  { label: "Reports",    href: "/reports",  icon: <SummarizeIcon fontSize="small" /> },
  { label: "Logs",       href: "/logs",     icon: <ListAltIcon fontSize="small" /> },
  { label: "Metrics",    href: "/metrics",  icon: <BarChartIcon fontSize="small" /> },
];

interface SidebarProps {
  mobileOpen?: boolean;
  onMobileClose?: () => void;
}

function NavContent({ onClose }: { onClose?: () => void }) {
  const pathname = usePathname();
  return (
    <>
      {/* Logo */}
      <Box sx={{ px: 2.5, py: 2.5, display: "flex", alignItems: "center", gap: 1 }}>
        <SmartToyIcon sx={{ color: "primary.main", fontSize: 26 }} />
        <Box>
          <Typography variant="subtitle2" sx={{ lineHeight: 1.1, color: "text.primary" }}>
            SRE Agents
          </Typography>
          <Typography variant="caption" sx={{ color: "text.secondary" }}>
            Multi-Agent System
          </Typography>
        </Box>
      </Box>

      <Divider />

      {/* Nav */}
      <List dense sx={{ px: 1, pt: 1 }}>
        {NAV.map(({ label, href, icon }) => {
          const active = pathname === href;
          return (
            <ListItem key={href} disablePadding sx={{ mb: 0.25 }}>
              <ListItemButton
                component={Link}
                href={href}
                selected={active}
                onClick={onClose}
                sx={{
                  borderRadius: 1.5,
                  py: 0.85,
                  "&.Mui-selected": {
                    bgcolor: "rgba(59,130,246,0.15)",
                    color: "primary.main",
                    "& .MuiListItemIcon-root": { color: "primary.main" },
                  },
                  "&:hover:not(.Mui-selected)": { bgcolor: "action.hover" },
                }}
              >
                <ListItemIcon sx={{ minWidth: 34, color: "text.secondary" }}>
                  {icon}
                </ListItemIcon>
                <ListItemText
                  primary={label}
                  primaryTypographyProps={{ fontSize: "0.85rem", fontWeight: active ? 600 : 400 }}
                />
              </ListItemButton>
            </ListItem>
          );
        })}
      </List>

      {/* Footer */}
      <Box sx={{ mt: "auto", px: 2.5, py: 2, borderTop: "1px solid", borderColor: "divider" }}>
        <Typography variant="caption" sx={{ color: "text.secondary" }}>
          strands-agents v0.1.0
        </Typography>
      </Box>
    </>
  );
}

export default function Sidebar({ mobileOpen = false, onMobileClose }: SidebarProps) {
  const theme = useTheme();
  const isDesktop = useMediaQuery(theme.breakpoints.up("md"));

  const drawerSx = {
    width: SIDEBAR_WIDTH,
    flexShrink: 0,
    "& .MuiDrawer-paper": {
      width: SIDEBAR_WIDTH,
      boxSizing: "border-box",
      bgcolor: "background.paper",
      borderRight: "1px solid",
      borderColor: "divider",
      display: "flex",
      flexDirection: "column",
    },
  };

  if (isDesktop) {
    return (
      <Drawer variant="permanent" sx={drawerSx}>
        <NavContent />
      </Drawer>
    );
  }

  return (
    <Drawer
      variant="temporary"
      open={mobileOpen}
      onClose={onMobileClose}
      ModalProps={{ keepMounted: true }}
      sx={{ ...drawerSx, display: { md: "none" } }}
    >
      <NavContent onClose={onMobileClose} />
    </Drawer>
  );
}
