import { useEffect, useState } from "react";

export type Mode = "light" | "dark";

/** Chart tokens per mode (validated reference palette; dark steps are selected, not flipped). */
export const TOKENS = {
  light: {
    surface: "#ffffff",
    ink: "#191919",
    muted: "#666666",
    grid: "#e7e7e7",
    axis: "#c2c2c2",
    land: "#efefef",
    border: "#ffffff",
    series: ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"],
    seq: ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"],
    up: "#1757ac",
    down: "#c4302f",
  },
  dark: {
    surface: "#191919",
    ink: "#efefef",
    muted: "#9c9c9c",
    grid: "#303030",
    axis: "#474747",
    land: "#2a2a2a",
    border: "#191919",
    series: ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"],
    seq: ["#0e3d7e", "#1757ac", "#2370cd", "#338ced", "#6aabf1", "#9dc8f7", "#cce3fd"],
    up: "#519ced",
    down: "#eb6263",
  },
} as const;
export type Tokens = (typeof TOKENS)[Mode];

/** Marker shapes paired with the eight region colours (identity never relies on colour alone). */
export const SYMBOLS = [
  "circle",
  "square",
  "diamond",
  "triangle-up",
  "triangle-down",
  "cross",
  "x",
  "star",
] as const;

function systemMode(): Mode {
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

/** Follows the OS setting unless the viewer picks a theme with the toggle. */
export function useTheme(): [Mode, (m: Mode) => void] {
  const [override, setOverride] = useState<Mode | null>(
    () => (localStorage.getItem("theme") as Mode | null) ?? null,
  );
  const [system, setSystem] = useState<Mode>(systemMode);

  useEffect(() => {
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const onChange = () => setSystem(systemMode());
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);

  const mode = override ?? system;
  useEffect(() => {
    document.documentElement.dataset.theme = mode;
  }, [mode]);

  const set = (m: Mode) => {
    localStorage.setItem("theme", m);
    setOverride(m);
  };
  return [mode, set];
}

/** Shared Plotly layout: transparent surfaces, hairline grid, system font. */
export function baseLayout(t: Tokens): Partial<Plotly.Layout> {
  const axis = {
    gridcolor: t.grid,
    linecolor: t.axis,
    zerolinecolor: t.axis,
    tickfont: { color: t.muted, size: 11 },
    title: { font: { color: t.muted, size: 12 } },
    automargin: true,
  };
  return {
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: { family: 'system-ui, -apple-system, "Segoe UI", sans-serif', color: t.ink, size: 12 },
    margin: { l: 10, r: 10, t: 10, b: 10 },
    xaxis: { ...axis },
    yaxis: { ...axis },
    hoverlabel: {
      bgcolor: t.surface,
      bordercolor: t.axis,
      font: { color: t.ink, family: 'system-ui, -apple-system, "Segoe UI", sans-serif' },
    },
    legend: { font: { color: t.muted, size: 11 } },
  };
}
