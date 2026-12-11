import { useEffect, useMemo, useState } from "react";
import { fmt, signed } from "../data";
import type { CountryLatest, Factor, FactorMap, ModelSpec } from "../types";
import { FACTORS, SHORT_LABEL } from "../types";
import { CountryPicker } from "./CountryCard";

interface Props {
  model: ModelSpec;
  countries: CountryLatest[];
  selected: string;
  onSelect: (c: string) => void;
}

const startValues = (c: CountryLatest): FactorMap =>
  Object.fromEntries(FACTORS.map((f) => [f, c.z[f] ?? 0])) as FactorMap;

/** Sliders work in SDs from the world average, so they read the same whatever the units. */
export function Simulator({ model, countries, selected, onSelect }: Props) {
  const country = countries.find((c) => c.country === selected)!;
  const [z, setZ] = useState<FactorMap>(() => startValues(country));
  useEffect(() => setZ(startValues(country)), [country]);

  const range = (f: Factor) => ({
    min: (model.min[f] - model.means[f]) / model.stds[f],
    max: (model.max[f] - model.means[f]) / model.stds[f],
  });

  const predict = (values: FactorMap) =>
    FACTORS.reduce(
      (s, f) => s + model.coefficients[f] * (model.means[f] + values[f] * model.stds[f]),
      model.intercept,
    );
  const start = predict(startValues(country));
  const now = predict(z);

  const sorted = useMemo(
    () => Object.fromEntries(FACTORS.map((f) => [f, countries.map((c) => c.z[f]).filter((v): v is number => v !== null).sort((a, b) => a - b)])) as FactorMap<number[]>,
    [countries],
  );
  const share = (f: Factor, v: number) => sorted[f].filter((x) => x < v).length / sorted[f].length;

  return (
    <section id="simulator" aria-labelledby="sim-title">
      <h2 id="sim-title">What-if simulator</h2>
      <p className="section-lede">
        Start from a country and move the factors. The score is the latest-year regression’s
        prediction (R² = {fmt(model.r2)}, {model.n} countries).
      </p>
      <div className="controls">
        <CountryPicker id="sim-country" countries={countries} selected={selected} onSelect={onSelect} />
        <button type="button" className="ghost" onClick={() => setZ(startValues(country))}>
          Reset to {country.country}
        </button>
      </div>
      <div className="sim">
        <div className="sliders">
          {FACTORS.map((f) => {
            const { min, max } = range(f);
            return (
              <div className="slider-row" key={f}>
                <label htmlFor={`sim-${f}`}>
                  {SHORT_LABEL[f]}
                  <span className="muted small">
                    {signed(z[f])} SD · higher than {Math.round(share(f, z[f]) * 100)}% of countries
                  </span>
                </label>
                <input
                  id={`sim-${f}`}
                  type="range"
                  min={min}
                  max={max}
                  step={0.05}
                  value={Math.min(max, Math.max(min, z[f]))}
                  onChange={(e) => setZ({ ...z, [f]: Number(e.target.value) })}
                  aria-valuetext={`${signed(z[f])} standard deviations`}
                />
              </div>
            );
          })}
        </div>
        <div className="sim-result" aria-live="polite">
          <p className="muted small">Predicted life evaluation</p>
          <p className="big">{fmt(Math.min(10, Math.max(0, now)))}</p>
          <p className={now - start >= 0 ? "delta up" : "delta down"}>
            {signed(now - start)} vs {country.country}’s predicted {fmt(start)}
          </p>
          <p className="small muted">Actual {country.country}: {fmt(country.life_ladder)}</p>
        </div>
      </div>
      <p className="note">
        <strong>Associational, not causal.</strong> The simulator shows how happiness differs
        between countries that differ in these factors. It does not show what would happen if a
        country changed one of them. For GDP in particular, the within-country model finds a
        much weaker link than the cross-country gap implies.
      </p>
    </section>
  );
}
