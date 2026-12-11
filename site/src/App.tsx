import { useEffect, useState } from "react";
import { CountryCard } from "./components/CountryCard";
import { Hero } from "./components/Hero";
import { ImportanceSection } from "./components/ImportanceSection";
import { MapSection } from "./components/MapSection";
import { Methodology } from "./components/Methodology";
import { ScatterSection } from "./components/ScatterSection";
import { Simulator } from "./components/Simulator";
import { loadData } from "./data";
import { TOKENS, useTheme } from "./theme";
import type { SiteData } from "./types";

const DEFAULT_COUNTRY = "Türkiye";

export default function App() {
  const [data, setData] = useState<SiteData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [country, setCountry] = useState(DEFAULT_COUNTRY);
  const [mode, setMode] = useTheme();
  const t = TOKENS[mode];

  useEffect(() => {
    loadData()
      .then((d) => {
        setData(d);
        if (!d.countries.some((c) => c.country === DEFAULT_COUNTRY)) setCountry(d.countries[0].country);
      })
      .catch((e: Error) => setError(e.message));
  }, []);

  if (error)
    return (
      <main className="page">
        <p role="alert">The data didn’t load ({error}). Reload the page to try again.</p>
      </main>
    );
  if (!data) return <main className="page" aria-busy="true" />;

  const { countries, timeseries, importance, model, meta } = data;
  return (
    <>
      <nav className="topbar" aria-label="Sections">
        <a href="#map">Map</a>
        <a href="#factors">Factors</a>
        <a href="#importance">What matters</a>
        <a href="#country">Countries</a>
        <a href="#simulator">Simulator</a>
        <a href="#methods">Methods</a>
        <button
          type="button"
          className="ghost theme-toggle"
          onClick={() => setMode(mode === "dark" ? "light" : "dark")}
          aria-label={`Switch to ${mode === "dark" ? "light" : "dark"} theme`}
          title={`Switch to ${mode === "dark" ? "light" : "dark"} theme`}
        >
          {mode === "dark" ? "☀" : "☾"}
        </button>
      </nav>
      <main className="page">
        <Hero importance={importance} meta={meta} />
        <MapSection ts={timeseries} defaultYear={meta.latest_year} t={t} />
        <ScatterSection countries={countries} meta={meta} t={t} />
        <ImportanceSection imp={importance} t={t} />
        <CountryCard countries={countries} ts={timeseries} meta={meta} selected={country} onSelect={setCountry} t={t} />
        <Simulator model={model} countries={countries} selected={country} onSelect={setCountry} />
        <Methodology meta={meta} imp={importance} />
      </main>
      <footer className="footer">
        <p>
          Data: <a href={meta.data_url}>{meta.edition}</a>, based on the Gallup World Poll.{" "}
          {meta.citation}
        </p>
        <p>
          Code and analysis: <a href={meta.repo_url}>GitHub repository</a> · MIT License
        </p>
      </footer>
    </>
  );
}
