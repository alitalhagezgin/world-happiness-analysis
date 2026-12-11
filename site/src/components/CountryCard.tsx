import { useEffect, useMemo, useState } from "react";
import { fmt, signed } from "../data";
import { baseLayout, type Tokens } from "../theme";
import type { CountryLatest, Meta, TimeSeries } from "../types";
import { FACTORS, SHORT_LABEL } from "../types";
import { Plot } from "./Plot";

interface Props {
  countries: CountryLatest[];
  ts: TimeSeries;
  meta: Meta;
  selected: string;
  onSelect: (c: string) => void;
  t: Tokens;
}

export function CountryPicker({
  id,
  countries,
  selected,
  onSelect,
}: Pick<Props, "countries" | "selected" | "onSelect"> & { id: string }) {
  const [text, setText] = useState(selected);
  useEffect(() => setText(selected), [selected]);
  const names = useMemo(() => countries.map((c) => c.country).sort((a, b) => a.localeCompare(b)), [countries]);
  const commit = (value: string) => {
    const match = names.find((n) => n.toLowerCase() === value.trim().toLowerCase());
    if (match) onSelect(match);
  };
  return (
    <div className="picker">
      <label htmlFor={id}>Country</label>
      <input
        id={id}
        list={`${id}-list`}
        value={text}
        placeholder="Type to search…"
        onChange={(e) => {
          setText(e.target.value);
          commit(e.target.value);
        }}
        onBlur={() => setText(selected)}
        onFocus={(e) => e.target.select()}
      />
      <datalist id={`${id}-list`}>
        {names.map((n) => (
          <option key={n} value={n} />
        ))}
      </datalist>
    </div>
  );
}

export function CountryCard({ countries, ts, meta, selected, onSelect, t }: Props) {
  const c = countries.find((x) => x.country === selected)!;
  const rank = countries.findIndex((x) => x.country === selected) + 1;

  const factorData = useMemo<Plotly.Data[]>(() => {
    const fs = [...FACTORS].reverse();
    const z = fs.map((f) => c.z[f]);
    return [
      {
        type: "bar",
        orientation: "h",
        y: fs.map((f) => SHORT_LABEL[f]),
        x: z.map((v) => v ?? 0),
        // Colour by better/worse than average: more perceived corruption is worse.
        marker: {
          color: fs.map((f, i) => {
            const v = (z[i] ?? 0) * (f === "perceptions_of_corruption" ? -1 : 1);
            return v >= 0 ? t.up : t.down;
          }),
        },
        text: z.map((v) => (v === null ? "no data" : signed(v))),
        textposition: "outside",
        textfont: { color: t.ink },
        cliponaxis: false,
        hovertemplate: "<b>%{y}</b><br>%{text} SD vs world average<extra></extra>",
      },
    ];
  }, [c, t]);

  const factorLayout = useMemo<Partial<Plotly.Layout>>(() => {
    const base = baseLayout(t);
    // Leave room for the value labels outside the longest bar.
    const reach = Math.max(2.5, ...FACTORS.map((f) => Math.abs(c.z[f] ?? 0))) + 1.2;
    return {
      ...base,
      xaxis: { ...base.xaxis, range: [-reach, reach], zeroline: true, zerolinewidth: 1.5, title: { ...base.xaxis!.title, text: "SDs from world average" } },
      yaxis: { ...base.yaxis, gridcolor: "rgba(0,0,0,0)" },
      bargap: 0.45,
      showlegend: false,
    };
  }, [c, t]);

  const trendData = useMemo<Plotly.Data[]>(() => {
    const series = ts.countries[selected] ?? {};
    const years = ts.years.filter((y) => series[y] !== undefined);
    const last = years[years.length - 1];
    return [
      {
        type: "scatter",
        mode: "lines",
        name: "World mean",
        x: ts.years,
        y: ts.years.map((y) => ts.world[y]),
        line: { color: t.muted, width: 2 },
        hovertemplate: "World mean %{y:.2f}<extra></extra>",
      },
      {
        type: "scatter",
        mode: "lines+markers",
        name: selected,
        x: years,
        y: years.map((y) => series[y]),
        line: { color: t.series[0], width: 2 },
        marker: { size: 8, color: t.series[0], line: { color: t.surface, width: 2 } },
        hovertemplate: `${selected} %{y:.2f}<extra></extra>`,
      },
      {
        type: "scatter",
        mode: "text",
        x: [last, ts.years[ts.years.length - 1]],
        y: [series[last], ts.world[ts.years[ts.years.length - 1]]],
        text: [selected, "World"],
        textposition: "middle right",
        textfont: { color: t.ink, size: 11 },
        hoverinfo: "skip",
        showlegend: false,
      },
    ];
  }, [ts, selected, t]);

  const trendLayout = useMemo<Partial<Plotly.Layout>>(() => {
    const base = baseLayout(t);
    return {
      ...base,
      xaxis: { ...base.xaxis, range: [ts.years[0] - 0.5, ts.years[ts.years.length - 1] + 2.5], dtick: 2 },
      yaxis: { ...base.yaxis, title: { ...base.yaxis!.title, text: "Life evaluation" } },
      showlegend: false,
      hovermode: "x unified",
    };
  }, [ts, t]);

  return (
    <section id="country" aria-labelledby="country-title">
      <h2 id="country-title">Country profile</h2>
      <div className="controls">
        <CountryPicker id="profile-country" countries={countries} selected={selected} onSelect={onSelect} />
      </div>
      <div className="country-head">
        <div>
          <p className="country-name">{c.country}</p>
          <p className="muted">{c.region}</p>
        </div>
        <dl className="tiles compact">
          <div>
            <dt>Life evaluation {meta.latest_year}</dt>
            <dd>{fmt(c.life_ladder)}</dd>
          </div>
          <div>
            <dt>Rank</dt>
            <dd>
              {rank} <span className="muted small">of {countries.length}</span>
            </dd>
          </div>
          <div>
            <dt>Model predicts</dt>
            <dd>{c.predicted === null ? "—" : fmt(c.predicted)}</dd>
          </div>
          <div>
            <dt>Residual</dt>
            <dd>{c.residual === null ? "—" : signed(c.residual)}</dd>
          </div>
        </dl>
      </div>
      <div className="grid-2">
        <div>
          <h3>Factors vs world average</h3>
          <Plot data={factorData} layout={factorLayout} height={300} ariaLabel={`${c.country} factors compared with the world average`} />
          <p className="small muted">Blue = better than the world average, red = worse (for perceived corruption, higher is worse).</p>
        </div>
        <div>
          <h3>Happiness over time</h3>
          <Plot data={trendData} layout={trendLayout} height={300} ariaLabel={`${c.country} life evaluation over time`} />
        </div>
      </div>
    </section>
  );
}
