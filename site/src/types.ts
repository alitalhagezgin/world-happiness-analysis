export const FACTORS = [
  "log_gdp_per_capita",
  "social_support",
  "healthy_life_expectancy",
  "freedom_to_make_life_choices",
  "generosity",
  "perceptions_of_corruption",
] as const;
export type Factor = (typeof FACTORS)[number];
export type FactorMap<T = number> = Record<Factor, T>;

export interface CountryLatest extends FactorMap<number | null> {
  country: string;
  iso3: string;
  region: string;
  region_group: string;
  life_ladder: number;
  z: FactorMap<number | null>;
  predicted: number | null;
  residual: number | null;
}

export interface TimeSeries {
  years: number[];
  world: Record<string, number>;
  countries: Record<string, Record<string, number>>;
  iso3: Record<string, string>;
  region_group: Record<string, string>;
}

export interface FactorImportance {
  factor: Factor;
  label: string;
  beta: number;
  ci_low: number;
  ci_high: number;
  p: number;
  shapley_r2: number | null;
  shapley_share: number | null;
  vif: number | null;
}

export interface ModelImportance {
  label: string;
  n: number;
  r2: number;
  factors: FactorImportance[];
}

export interface Importance {
  key_factors: Factor[];
  cross_section: ModelImportance;
  panel: ModelImportance;
  country_fe: ModelImportance;
}

export interface ModelSpec {
  year: number;
  n: number;
  r2: number;
  intercept: number;
  coefficients: FactorMap;
  means: FactorMap;
  stds: FactorMap;
  min: FactorMap;
  max: FactorMap;
  target: { min: number; max: number };
  labels: FactorMap<string>;
}

export interface Meta {
  title: string;
  source: string;
  edition: string;
  source_file: string;
  data_url: string;
  repo_url: string;
  citation: string;
  factor_units: "raw" | "contribution";
  target_label: string;
  year_range: [number, number];
  factor_year_range: [number, number];
  latest_year: number;
  latest_year_rule: string;
  n_countries: number;
  n: {
    latest_year_complete: number;
    cross_section: number;
    panel_pooled: number;
    panel_country_fe: number;
  };
}

export interface SiteData {
  countries: CountryLatest[];
  timeseries: TimeSeries;
  importance: Importance;
  model: ModelSpec;
  meta: Meta;
}

export const SHORT_LABEL: FactorMap<string> = {
  log_gdp_per_capita: "GDP per capita",
  social_support: "Social support",
  healthy_life_expectancy: "Healthy life expectancy",
  freedom_to_make_life_choices: "Freedom",
  generosity: "Generosity",
  perceptions_of_corruption: "Perceived corruption",
};

export const REGION_GROUPS = [
  "Western Europe",
  "North America & ANZ",
  "Latin America & Caribbean",
  "Eastern Europe & CIS",
  "East & Southeast Asia",
  "South Asia",
  "Middle East & N. Africa",
  "Sub-Saharan Africa",
] as const;
