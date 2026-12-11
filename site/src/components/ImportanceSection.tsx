import { useMemo, useState } from "react";
import { fmt, pct } from "../data";
import { baseLayout, type Tokens } from "../theme";
import type { Importance, ModelImportance } from "../types";
import { SHORT_LABEL } from "../types";
import { Plot } from "./Plot";
import { Segmented } from "./Segmented";

type Key = "cross_section" | "panel" | "country_fe";
const OPTIONS: { value: Key; label: string }[] = [
  { value: "cross_section", label: "Cross-section" },
  { value: "panel", label: "Pooled panel" },
  { value: "country_fe", label: "Within-country" },
];

function WithinExplainer({ imp }: { imp: Importance }) {
  const get = (m: ModelImportance, f: string) => m.factors.find((x) => x.factor === f)!;
  const between = get(imp.cross_section, "log_gdp_per_capita");
  const within = get(imp.country_fe, "log_gdp_per_capita");
  const significant = within.ci_low > 0 || within.ci_high < 0;
  return (
    <p className="note">
      <strong>Between vs within.</strong> Across countries, a 1 SD richer country is{" "}
      {fmt(between.beta)} SD happier, other factors held equal. Within a country over time
      (comparing each country only with itself), the GDP coefficient is {fmt(within.beta)} [
      {fmt(within.ci_low)}, {fmt(within.ci_high)}]
      {significant ? "." : ", not distinguishable from zero."} Rich countries are happier, but
      year-to-year changes in a country’s relative income track its happiness much less
      closely. That gap is expected: GDP moves slowly, the yearly scores are three-year
      averages, and part of the cross-country gap reflects institutions and history that
      come with wealth rather than income itself.
    </p>
  );
}

export function ImportanceSection({ imp, t }: { imp: Importance; t: Tokens }) {
  const [key, setKey] = useState<Key>("cross_section");
  const model = imp[key];

  // Fixed order (by cross-section Shapley share) so bars don't jump when toggling.
  const order = useMemo(
    () =>
      [...imp.cross_section.factors]
        .sort((a, b) => (a.shapley_share ?? 0) - (b.shapley_share ?? 0))
        .map((f) => f.factor),
    [imp],
  );
  const rows = order.map((f) => model.factors.find((x) => x.factor === f)!);
  const labels = rows.map((r) => SHORT_LABEL[r.factor]);
  const hasShapley = rows.every((r) => r.shapley_share !== null);

  const betaData = useMemo<Plotly.Data[]>(
    () => [
      {
        type: "bar",
        orientation: "h",
        y: labels,
        x: rows.map((r) => r.beta),
        marker: { color: t.series[0] },
        error_x: {
          type: "data",
          symmetric: false,
          array: rows.map((r) => r.ci_high - r.beta),
          arrayminus: rows.map((r) => r.beta - r.ci_low),
          color: t.ink,
          thickness: 1.5,
          width: 4,
        },
        customdata: rows.map((r) => [r.ci_low, r.ci_high, r.p]),
        hovertemplate: "<b>%{y}</b><br>β = %{x:.2f}<br>95% CI [%{customdata[0]:.2f}, %{customdata[1]:.2f}]<br>p = %{customdata[2]:.3f}<extra></extra>",
      },
    ],
    [rows, labels, t],
  );

  const shareData = useMemo<Plotly.Data[]>(
    () => [
      {
        type: "bar",
        orientation: "h",
        y: labels,
        x: rows.map((r) => (r.shapley_share ?? 0) * 100),
        marker: { color: t.series[0] },
        text: rows.map((r) => pct(r.shapley_share ?? 0)),
        textposition: "outside",
        textfont: { color: t.ink },
        cliponaxis: false,
        hovertemplate: "<b>%{y}</b><br>%{x:.1f}% of explained variance<extra></extra>",
      },
    ],
    [rows, labels, t],
  );

  const layout = (title: string, range?: [number, number]): Partial<Plotly.Layout> => {
    const base = baseLayout(t);
    return {
      ...base,
      xaxis: { ...base.xaxis, title: { ...base.xaxis!.title, text: title }, range, zeroline: true },
      yaxis: { ...base.yaxis, gridcolor: "rgba(0,0,0,0)" },
      bargap: 0.45,
      showlegend: false,
    };
  };

  return (
    <section id="importance" aria-labelledby="importance-title">
      <h2 id="importance-title">What matters most?</h2>
      <p className="section-lede">
        All six factors in one regression, on standardized variables: each bar is the change in
        happiness (in SDs) for a 1 SD change in that factor, holding the other five fixed.
        The Shapley share splits the model’s R² fairly between correlated factors.
      </p>
      <div className="controls">
        <Segmented label="Model" options={OPTIONS} value={key} onChange={setKey} />
        <span className="stat">
          {model.label} · N = {model.n} · R² = {fmt(model.r2)}
          {key !== "cross_section" ? " (within)" : ""}
        </span>
      </div>
      <div className={hasShapley ? "grid-2" : ""}>
        <div>
          <h3>Standardized β with 95% CI</h3>
          <Plot data={betaData} layout={layout("Standardized β")} height={320} ariaLabel="Standardized coefficients" />
        </div>
        {hasShapley && (
          <div>
            <h3>Share of explained variance (Shapley)</h3>
            <Plot data={shareData} layout={layout("% of R²", [0, 42])} height={320} ariaLabel="Shapley R² shares" />
          </div>
        )}
      </div>
      {key === "country_fe" && <WithinExplainer imp={imp} />}
      <details>
        <summary>Show as table</summary>
        <table>
          <thead>
            <tr>
              <th>Factor</th>
              <th>β</th>
              <th>95% CI</th>
              <th>p</th>
              {hasShapley && <th>Shapley share</th>}
              {key === "cross_section" && <th>VIF</th>}
            </tr>
          </thead>
          <tbody>
            {[...rows].reverse().map((r) => (
              <tr key={r.factor}>
                <td>{SHORT_LABEL[r.factor]}</td>
                <td>{fmt(r.beta)}</td>
                <td>
                  [{fmt(r.ci_low)}, {fmt(r.ci_high)}]
                </td>
                <td>{r.p < 0.001 ? "<0.001" : fmt(r.p, 3)}</td>
                {hasShapley && <td>{pct(r.shapley_share ?? 0)}</td>}
                {key === "cross_section" && <td>{fmt(r.vif ?? 0)}</td>}
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  );
}
