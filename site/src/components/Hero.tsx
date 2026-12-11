import { fmt, pct } from "../data";
import type { Factor, Importance, Meta } from "../types";
import { SHORT_LABEL } from "../types";

const PLAIN: Partial<Record<Factor, string>> = {
  log_gdp_per_capita: "money (GDP per capita)",
  healthy_life_expectancy: "health (healthy life expectancy)",
  freedom_to_make_life_choices: "freedom",
};

/** Builds the headline from importance.json, so it always matches the latest run. */
export function keyFinding(importance: Importance): string {
  const cs = importance.cross_section;
  const top = [...cs.factors].sort((a, b) => (b.shapley_share ?? 0) - (a.shapley_share ?? 0))[0];
  const keys = cs.factors
    .filter((f) => importance.key_factors.includes(f.factor))
    .sort((a, b) => b.beta - a.beta);
  const name = (f: Factor) => PLAIN[f] ?? SHORT_LABEL[f].toLowerCase();
  const [first, ...rest] = keys;
  const others = rest.map((f) => `${name(f.factor)} (β = ${fmt(f.beta)})`).join(" and ");
  return (
    `${SHORT_LABEL[top.factor]} explains the largest share of why some countries are happier ` +
    `than others (${pct(top.shapley_share ?? 0)} of the model's explained variance). Of money, ` +
    `health and freedom, ${name(first.factor)} has the strongest independent link ` +
    `(β = ${fmt(first.beta)}), ahead of ${others}.`
  );
}

export function Hero({ importance, meta }: { importance: Importance; meta: Meta }) {
  const cs = importance.cross_section;
  return (
    <header className="hero">
      <p className="eyebrow">
        {meta.edition} · {meta.latest_year} · {meta.n.cross_section} countries
      </p>
      <h1>What actually makes countries happy?</h1>
      <p className="lede">{keyFinding(importance)}</p>
      <dl className="tiles">
        <div>
          <dt>Variance explained</dt>
          <dd>R² = {fmt(cs.r2)}</dd>
        </div>
        <div>
          <dt>Countries in model</dt>
          <dd>{cs.n}</dd>
        </div>
        <div>
          <dt>Years of data</dt>
          <dd>
            {meta.year_range[0]}–{meta.year_range[1]}
          </dd>
        </div>
      </dl>
    </header>
  );
}
