import { useMemo, useState } from "react";
import { fmt, linearFit } from "../data";
import { baseLayout, SYMBOLS, type Tokens } from "../theme";
import type { CountryLatest, Factor, Meta } from "../types";
import { REGION_GROUPS, SHORT_LABEL } from "../types";
import { Plot } from "./Plot";
import { Segmented } from "./Segmented";

const OPTIONS: { value: Factor; label: string }[] = [
  { value: "log_gdp_per_capita", label: "Money" },
  { value: "healthy_life_expectancy", label: "Health" },
  { value: "freedom_to_make_life_choices", label: "Freedom" },
];

export function axisTitle(f: Factor, meta: Meta) {
  return meta.factor_units === "contribution"
    ? `${SHORT_LABEL[f]} (WHR contribution to score)`
    : SHORT_LABEL[f];
}

export function ScatterSection({ countries, meta, t }: { countries: CountryLatest[]; meta: Meta; t: Tokens }) {
  const [factor, setFactor] = useState<Factor>("log_gdp_per_capita");

  const points = useMemo(
    () => countries.filter((c) => c[factor] !== null) as (CountryLatest & Record<Factor, number>)[],
    [countries, factor],
  );
  const fit = useMemo(() => linearFit(points.map((p) => p[factor]), points.map((p) => p.life_ladder)), [points, factor]);

  const data = useMemo<Plotly.Data[]>(() => {
    const traces: Plotly.Data[] = REGION_GROUPS.map((group, i) => {
      const sub = points.filter((p) => p.region_group === group);
      return {
        type: "scatter",
        mode: "markers",
        name: group,
        x: sub.map((p) => p[factor]),
        y: sub.map((p) => p.life_ladder),
        text: sub.map((p) => p.country),
        customdata: sub.map((p) => p.region),
        marker: { color: t.series[i], symbol: SYMBOLS[i], size: 9, line: { color: t.surface, width: 1 } },
        hovertemplate: "<b>%{text}</b><br>%{customdata}<br>Life evaluation %{y:.2f}<br>Factor %{x:.2f}<extra></extra>",
      };
    });
    const xs = points.map((p) => p[factor]);
    const [x0, x1] = [Math.min(...xs), Math.max(...xs)];
    traces.push({
      type: "scatter",
      mode: "lines",
      name: "OLS fit",
      x: [x0, x1],
      y: [fit.intercept + fit.slope * x0, fit.intercept + fit.slope * x1],
      line: { color: t.ink, width: 2 },
      hoverinfo: "skip",
    });
    return traces;
  }, [points, factor, fit, t]);

  const layout = useMemo<Partial<Plotly.Layout>>(() => {
    const base = baseLayout(t);
    return {
      ...base,
      xaxis: { ...base.xaxis, title: { ...base.xaxis!.title, text: axisTitle(factor, meta) } },
      yaxis: { ...base.yaxis, title: { ...base.yaxis!.title, text: "Life evaluation (0–10)" } },
      legend: { ...base.legend, orientation: "h", y: -0.22 },
      hovermode: "closest",
    };
  }, [factor, meta, t]);

  return (
    <section id="factors" aria-labelledby="factors-title">
      <h2 id="factors-title">Money vs health vs freedom</h2>
      <p className="section-lede">
        Each dot is a country in {meta.latest_year}. Click a region in the legend to hide it,
        double-click to isolate it.
      </p>
      <div className="controls">
        <Segmented label="Factor" options={OPTIONS} value={factor} onChange={setFactor} />
        <span className="stat">
          r = <strong>{fmt(fit.r)}</strong> · R² = <strong>{fmt(fit.r2)}</strong> · N = {fit.n}
        </span>
      </div>
      <Plot data={data} layout={layout} height={460} ariaLabel={`Scatter of life evaluation against ${SHORT_LABEL[factor]}`} />
    </section>
  );
}
