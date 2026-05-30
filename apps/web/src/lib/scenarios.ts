export type ScenarioCatalogItem = {
  id: string;
  label: string;
  default_shock_pct: number;
  factor: string;
};

export type ScenarioOptions = {
  scenario_ids: string[];
  shock_overrides: Record<string, number>;
};

export type ScenarioSelection = {
  scenarioId: string;
  shockPct: number;
};

const BASE_NAMES: Record<string, string> = {
  us_equity_crash: "US Equities",
  tech_crash: "Tech Stocks",
  oil_rally: "Oil",
  rates_up: "Yields",
};

export function formatScenarioLabel(scenarioId: string, shockPct: number): string {
  const base = BASE_NAMES[scenarioId] ?? scenarioId.replace(/_/g, " ");
  if (shockPct >= 0) {
    return `${base} +${shockPct.toFixed(0)}%`;
  }
  return `${base} ${shockPct.toFixed(0)}%`;
}

export function shockPctToDecimal(pct: number): number {
  return pct / 100;
}

export function shockDecimalToPct(decimal: number): number {
  return decimal * 100;
}

/** Linear preview when user adjusts magnitude without re-running analysis. */
export function scaleScenarioPct(
  basePct: number,
  newShockPct: number,
  defaultShockPct: number
): number {
  if (defaultShockPct === 0) return basePct;
  return (basePct * newShockPct) / defaultShockPct;
}

export function buildScenarioOptions(
  scenarioId: string,
  shockPct: number
): ScenarioOptions {
  return {
    scenario_ids: [scenarioId],
    shock_overrides: { [scenarioId]: shockPctToDecimal(shockPct) },
  };
}

export const FALLBACK_CATALOG: ScenarioCatalogItem[] = [
  { id: "us_equity_crash", label: "US Equities -20%", default_shock_pct: -20, factor: "equity" },
  { id: "tech_crash", label: "Tech Stocks -25%", default_shock_pct: -25, factor: "growth" },
  { id: "oil_rally", label: "Oil +15%", default_shock_pct: 15, factor: "commodity" },
  { id: "rates_up", label: "Yields +50bps", default_shock_pct: -5, factor: "rates" },
];
