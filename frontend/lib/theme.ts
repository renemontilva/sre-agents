"use client";

import { createTheme } from "@mui/material/styles";
import type { PaletteMode } from "@mui/material";

export function createAppTheme(mode: PaletteMode) {
  const light = mode === "light";

  return createTheme({
    palette: {
      mode,
      primary:   { main: "#ec008c" },
      secondary: { main: "#ff4db8" },
      error:     { main: "#ef4444" },
      warning:   { main: "#f59e0b" },
      success:   { main: "#10b981" },
      background: {
        default: light ? "#f5f6f8" : "#1a1a1a",
        paper:   light ? "#ffffff" : "#2d2d2d",
      },
      text: {
        primary:   light ? "rgba(0,0,0,0.87)"  : "rgba(255,255,255,0.92)",
        secondary: light ? "rgba(0,0,0,0.54)"  : "rgba(255,255,255,0.55)",
      },
      divider: light ? "rgba(236,0,140,0.16)" : "rgba(236,0,140,0.22)",
    },

    typography: {
      fontFamily: '"Inter", "Roboto", "Helvetica", sans-serif',
      h4: { fontWeight: 700 },
      h5: { fontWeight: 700 },
      h6: { fontWeight: 600 },
      subtitle2: { fontWeight: 600 },
    },

    shape: { borderRadius: 12 },

    shadows: [
      "none",
      light ? "0 1px 2px rgba(0,0,0,0.04), 0 2px 8px rgba(0,0,0,0.04)" : "0 1px 4px rgba(0,0,0,0.4)",
      light ? "0 2px 4px rgba(0,0,0,0.06), 0 4px 16px rgba(0,0,0,0.05)" : "0 2px 8px rgba(0,0,0,0.5)",
      ...Array(22).fill("none"),
    ] as any,

    components: {
      MuiPaper: {
        defaultProps: { elevation: 1 },
        styleOverrides: {
          root: {
            backgroundImage: "none",
            border: "none",
          },
        },
      },
      MuiCard: {
        styleOverrides: {
          root: { backgroundImage: "none" },
        },
      },
      MuiChip: {
        styleOverrides: {
          root: { fontWeight: 600, fontSize: "0.7rem" },
        },
      },
      MuiTableCell: {
        styleOverrides: {
          head: {
            fontWeight: 600,
            fontSize: "0.72rem",
            textTransform: "uppercase",
            letterSpacing: "0.08em",
            color: light ? "rgba(0,0,0,0.45)" : "rgba(255,255,255,0.45)",
          },
        },
      },
      MuiButton: {
        styleOverrides: {
          root: { textTransform: "none", fontWeight: 600 },
        },
      },
    },
  });
}
