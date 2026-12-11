import type { SiteData } from "./types";

async function getJson<T>(name: string): Promise<T> {
  const res = await fetch(`${import.meta.env.BASE_URL}data/${name}.json`);
  if (!res.ok) throw new Error(`Could not load ${name}.json (HTTP ${res.status})`);
  return res.json() as Promise<T>;
}

export async function loadData(): Promise<SiteData> {
  const [countries, timeseries, importance, model, meta] = await Promise.all([
    getJson<SiteData["countries"]>("countries_latest"),
    getJson<SiteData["timeseries"]>("timeseries"),
    getJson<SiteData["importance"]>("importance"),
    getJson<SiteData["model"]>("model"),
    getJson<SiteData["meta"]>("meta"),
  ]);
  return { countries, timeseries, importance, model, meta };
}

/** Simple least-squares line, r and R² for the scatter section. */
export function linearFit(xs: number[], ys: number[]) {
  const n = xs.length;
  const mx = xs.reduce((a, b) => a + b, 0) / n;
  const my = ys.reduce((a, b) => a + b, 0) / n;
  let sxy = 0;
  let sxx = 0;
  let syy = 0;
  for (let i = 0; i < n; i++) {
    sxy += (xs[i] - mx) * (ys[i] - my);
    sxx += (xs[i] - mx) ** 2;
    syy += (ys[i] - my) ** 2;
  }
  const slope = sxy / sxx;
  const r = sxy / Math.sqrt(sxx * syy);
  return { slope, intercept: my - slope * mx, r, r2: r * r, n };
}

export const fmt = (v: number, digits = 2) =>
  v.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });

export const signed = (v: number, digits = 2) => `${v >= 0 ? "+" : "−"}${fmt(Math.abs(v), digits)}`;

export const pct = (v: number) => `${Math.round(v * 100)}%`;
