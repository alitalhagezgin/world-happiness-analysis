import { fmt } from "../data";
import type { Importance, Meta } from "../types";

export function Methodology({ meta, imp }: { meta: Meta; imp: Importance }) {
  const contribution = meta.factor_units === "contribution";
  const gdp = imp.cross_section.factors.find((f) => f.factor === "log_gdp_per_capita")!;
  return (
    <section id="methods" aria-labelledby="methods-title">
      <h2 id="methods-title">Methodology & caveats</h2>
      <div className="prose">
        <h3>Data</h3>
        <p>
          {meta.edition}, file “{meta.source_file}”. Target: {meta.target_label}, for{" "}
          {meta.n_countries} countries, {meta.year_range[0]}–{meta.year_range[1]}; the six
          explanatory factors are available for {meta.factor_year_range[0]}–
          {meta.factor_year_range[1]}. Analysis year: {meta.latest_year} ({meta.latest_year_rule.toLowerCase()}).
          Rows with missing values are dropped per analysis, not globally.
        </p>
        {contribution && (
          <p>
            In this file the factors are WHR’s “explained by” values, i.e. each edition’s
            regression coefficient × (factor − lowest country’s value), not raw GDP or years
            of life expectancy. Within one year that is a linear rescaling, so standardized
            coefficients, R², Shapley shares and correlations are identical to using raw
            values. Across years the scale changes, so the panel models standardize each
            factor within each year first (they compare countries’ relative positions). The
            corruption value is sign-flipped so that higher means more perceived corruption.
          </p>
        )}
        <h3>Models</h3>
        <ul>
          <li>
            <strong>Cross-section OLS</strong> ({meta.latest_year}, N = {meta.n.cross_section}):
            life evaluation on all six factors, with heteroskedasticity-robust (HC1) standard
            errors. Variables are z-scored to get standardized betas.
          </li>
          <li>
            <strong>Collinearity</strong>: variance inflation factors are all below{" "}
            {Math.ceil(Math.max(...imp.cross_section.factors.map((f) => f.vif ?? 0)))}. GDP and
            healthy life expectancy are strongly correlated, so their separate betas are less
            precise (GDP β = {fmt(gdp.beta)}, VIF {fmt(gdp.vif ?? 0)}).
          </li>
          <li>
            <strong>Shapley R² (dominance analysis)</strong>: the R² of all 64 subsets of the
            six factors, averaging each factor’s marginal contribution. Shares sum to 100%.
          </li>
          <li>
            <strong>Pooled panel</strong> (N = {meta.n.panel_pooled} country-years): same model
            with year fixed effects, standard errors clustered by country.
          </li>
          <li>
            <strong>Within-country</strong> (N = {meta.n.panel_country_fe}): country and year
            fixed effects, so only changes within each country over time are used.
          </li>
        </ul>
        <h3>Caveats</h3>
        <ul>
          <li>
            Correlation is not causation. Happiness may raise productivity and health as much
            as the reverse, and unmeasured factors (culture, institutions, conflict) shape
            both.
          </li>
          <li>
            Life evaluations are survey averages (about 1,000 people per country per year,
            pooled over three years); small differences between countries are within sampling
            error.
          </li>
          <li>
            Six factors are a deliberately small model. They explain most of the variation
            between countries, not between individuals.
          </li>
        </ul>
      </div>
    </section>
  );
}
