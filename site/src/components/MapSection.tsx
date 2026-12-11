import { useMemo, useState } from "react";
import { fmt } from "../data";
import { baseLayout, type Tokens } from "../theme";
import type { TimeSeries } from "../types";
import { Plot } from "./Plot";

interface Props {
  ts: TimeSeries;
  defaultYear: number;
  t: Tokens;
}

export function MapSection({ ts, defaultYear, t }: Props) {
  const [idx, setIdx] = useState(() => Math.max(0, ts.years.indexOf(defaultYear)));
  const year = ts.years[idx];

  const rows = useMemo(
    () =>
      Object.entries(ts.countries)
        .filter(([, series]) => series[year] !== undefined)
        .map(([country, series]) => ({ country, iso3: ts.iso3[country], value: series[year] })),
    [ts, year],
  );

  const data = useMemo<Plotly.Data[]>(
    () => [
      {
        type: "choropleth",
        locationmode: "ISO-3",
        locations: rows.map((r) => r.iso3),
        z: rows.map((r) => r.value),
        text: rows.map((r) => r.country),
        hovertemplate: "<b>%{text}</b><br>Life evaluation: %{z:.2f}<extra></extra>",
        zmin: 2.5,
        zmax: 8,
        colorscale: t.seq.map((c, i) => [i / (t.seq.length - 1), c]),
        marker: { line: { color: t.border, width: 0.5 } },
        colorbar: {
          title: { text: "0–10", font: { color: t.muted, size: 11 } },
          tickfont: { color: t.muted, size: 11 },
          thickness: 10,
          len: 0.7,
          outlinewidth: 0,
        },
      } as Plotly.Data,
    ],
    [rows, t],
  );

  const layout = useMemo<Partial<Plotly.Layout>>(
    () => ({
      ...baseLayout(t),
      margin: { l: 0, r: 0, t: 0, b: 0 },
      geo: {
        projection: { type: "natural earth", rotation: { lon: 0, lat: 0, roll: 0 } },
        center: { lon: 0, lat: 12 },
        lonaxis: { range: [-180, 180] },
        lataxis: { range: [-56, 84] },
        showframe: false,
        showcoastlines: false,
        showland: true,
        landcolor: t.land,
        showcountries: true,
        countrycolor: t.surface,
        showlakes: false,
        bgcolor: "rgba(0,0,0,0)",
      },
    }),
    [t],
  );

  const mean = rows.reduce((s, r) => s + r.value, 0) / rows.length;

  return (
    <section id="map" aria-labelledby="map-title">
      <h2 id="map-title">Happiness around the world</h2>
      <p className="section-lede">
        Average answer to “imagine a ladder from 0 (worst possible life) to 10 (best possible
        life): where do you stand?” Grey countries have no survey data for the selected year.
      </p>
      <div className="controls">
        <label htmlFor="year-slider">
          Year <strong>{year}</strong>
        </label>
        <input
          id="year-slider"
          type="range"
          min={0}
          max={ts.years.length - 1}
          step={1}
          value={idx}
          onChange={(e) => setIdx(Number(e.target.value))}
          aria-valuetext={String(year)}
        />
        <span className="muted">
          {rows.length} countries · mean {fmt(mean)}
        </span>
      </div>
      <Plot data={data} layout={layout} height={440} ariaLabel={`World map of life evaluations in ${year}`} />
    </section>
  );
}
