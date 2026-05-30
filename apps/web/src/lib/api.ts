import { getAppPasswordHeader } from "@/components/auth/AppGate";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type DistributionSnapshot = {
  total_usd: number;
  volatility_pct?: number | null;
  assets: Record<string, { weight: number; mtm_usd: number; price?: number }>;
};

export type PortfolioSnapshotListItem = {
  id: string;
  version: number;
  saved_at: string;
  name: string;
  holding_count: number;
  holdings: HoldingInput[];
  distribution: DistributionSnapshot | null;
};

export type PortfolioSnapshotDetail = {
  id: string;
  version: number;
  saved_at: string;
  name: string;
  holdings: HoldingInput[];
  distribution: DistributionSnapshot | null;
};

export type HoldingInput = {
  ticker: string;
  quantity: number;
  currency: string;
  name?: string;
  type?: string;
};

export type Portfolio = {
  id: string;
  name: string;
  holdings: HoldingInput[];
};

export type AnalysisResult = {
  total_usd: number;
  assets: Record<
    string,
    { price: number; change_pct: number; weight: number; mtm_usd: number }
  >;
  risk_metrics: {
    correlation_matrix: Record<string, Record<string, number>>;
    volatility_pct: number;
  };
  monte_carlo?: {
    years: number[];
    p10: number[];
    p50: number[];
    p90: number[];
  };
  scenarios?: Array<{
    scenario_id: string;
    label: string;
    portfolio_change_pct: number;
    asset_changes_pct?: Record<string, number>;
  }>;
};

export type SymbolSearchResult = {
  symbol: string;
  short_name: string | null;
  exchange: string | null;
  quote_type: string | null;
};

export type ScenarioOptions = {
  scenario_ids: string[];
  shock_overrides: Record<string, number>;
};

export type ScenarioCatalogItem = {
  id: string;
  label: string;
  default_shock_pct: number;
  factor: string;
};

export type AnalyzePortfolioResponse =
  | { status: "completed"; analysis_id: string; result: AnalysisResult; cached?: boolean }
  | { status: "pending"; analysis_id: string };

export type PollAnalysisResponse = {
  id: string;
  status: string;
  portfolio_id: string;
  include_monte_carlo: boolean;
  result?: AnalysisResult;
  error_message?: string | null;
};

export function formatApiError(body: unknown, fallback = "Request failed"): string {
  if (!body || typeof body !== "object") return fallback;
  const detail = (body as { detail?: unknown }).detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        if (typeof item === "string") return item;
        if (item && typeof item === "object" && "msg" in item) {
          return String((item as { msg: unknown }).msg);
        }
        return JSON.stringify(item);
      })
      .join("; ");
  }
  if (detail && typeof detail === "object") {
    return JSON.stringify(detail);
  }
  return fallback;
}

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function apiFetch(path: string, init?: RequestInit, token?: string) {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(init?.headers as Record<string, string>),
  };
  if (token) headers.Authorization = `Bearer ${token}`;
  const appPw = getAppPasswordHeader();
  if (appPw) headers["X-App-Password"] = appPw;

  const res = await fetch(`${API_URL}${path}`, { ...init, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new ApiError(formatApiError(err, res.statusText), res.status);
  }
  return res;
}

export async function checkApiHealth(): Promise<boolean> {
  try {
    const res = await fetch(`${API_URL}/health`, { cache: "no-store" });
    return res.ok;
  } catch {
    return false;
  }
}

export async function createPortfolio(
  name: string,
  holdings: HoldingInput[],
  token?: string
): Promise<Portfolio> {
  const res = await apiFetch(
    "/portfolios",
    { method: "POST", body: JSON.stringify({ name, holdings }) },
    token
  );
  return res.json();
}

export async function listPortfolios(token?: string): Promise<Portfolio[]> {
  const res = await apiFetch("/portfolios", undefined, token);
  return res.json();
}

export async function updatePortfolio(
  id: string,
  name: string,
  holdings: HoldingInput[],
  token?: string,
  distribution?: DistributionSnapshot | null,
  options?: { createSnapshot?: boolean }
): Promise<Portfolio> {
  const createSnapshot = options?.createSnapshot ?? false;
  const params = createSnapshot ? "?create_snapshot=true" : "?create_snapshot=false";
  const res = await apiFetch(
    `/portfolios/${id}${params}`,
    {
      method: "PUT",
      body: JSON.stringify({
        name,
        holdings,
        ...(distribution ? { distribution } : {}),
      }),
    },
    token
  );
  return res.json();
}

export async function listPortfolioSnapshots(
  portfolioId: string,
  token?: string
): Promise<PortfolioSnapshotListItem[]> {
  const res = await apiFetch(`/portfolios/${portfolioId}/snapshots`, undefined, token);
  return res.json();
}

export async function getPortfolioSnapshot(
  portfolioId: string,
  snapshotId: string,
  token?: string
): Promise<PortfolioSnapshotDetail> {
  const res = await apiFetch(
    `/portfolios/${portfolioId}/snapshots/${snapshotId}`,
    undefined,
    token
  );
  return res.json();
}

export async function deletePortfolioSnapshot(
  portfolioId: string,
  snapshotId: string,
  token?: string
): Promise<void> {
  await apiFetch(
    `/portfolios/${portfolioId}/snapshots/${snapshotId}`,
    { method: "DELETE" },
    token
  );
}

export async function fetchEmailMacroReport(
  holdings: HoldingInput[],
  portfolioId?: string,
  token?: string
): Promise<{ sent: boolean; recipient: string }> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (token) headers.Authorization = `Bearer ${token}`;
  const appPw = getAppPasswordHeader();
  if (appPw) headers["X-App-Password"] = appPw;

  const res = await fetch(`${API_URL}/portfolio/macro-report/email`, {
    method: "POST",
    headers,
    body: JSON.stringify({
      holdings,
      ...(portfolioId ? { portfolio_id: portfolioId } : {}),
    }),
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new ApiError(formatApiError(body, res.statusText), res.status);
  }
  return body;
}

export async function deletePortfolio(id: string, token?: string): Promise<void> {
  await apiFetch(`/portfolios/${id}`, { method: "DELETE" }, token);
}

export async function searchSymbols(q: string, limit = 8): Promise<SymbolSearchResult[]> {
  const params = new URLSearchParams({ q, limit: String(limit) });
  const res = await fetch(`${API_URL}/symbols/search?${params}`, { cache: "no-store" });
  if (!res.ok) return [];
  return res.json();
}

export async function fetchSymbolMeta(symbol: string): Promise<{ symbol: string; currency: string }> {
  const params = new URLSearchParams({ symbol: symbol.trim().toUpperCase() });
  const res = await fetch(`${API_URL}/symbols/meta?${params}`, { cache: "no-store" });
  if (!res.ok) {
    return { symbol: symbol.trim().toUpperCase(), currency: "USD" };
  }
  return res.json();
}

export async function fetchScenarioCatalog(): Promise<
  Array<{
    id: string;
    label: string;
    default_shock_pct: number;
    factor: string;
  }>
> {
  const res = await fetch(`${API_URL}/scenarios`, { cache: "no-store" });
  if (!res.ok) return [];
  return res.json();
}

export async function analyzePortfolio(
  id: string,
  options: {
    monte_carlo?: boolean;
    async_job?: boolean;
    scenario_options?: ScenarioOptions;
  },
  token?: string
): Promise<AnalyzePortfolioResponse> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (token) headers.Authorization = `Bearer ${token}`;
  const appPw = getAppPasswordHeader();
  if (appPw) headers["X-App-Password"] = appPw;

  const res = await fetch(`${API_URL}/portfolios/${id}/analyze`, {
    method: "POST",
    headers,
    body: JSON.stringify({
      monte_carlo: options.monte_carlo ?? false,
      async_job: options.async_job ?? false,
      ...(options.scenario_options ? { scenario_options: options.scenario_options } : {}),
    }),
  });

  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new ApiError(formatApiError(body, res.statusText), res.status);
  }
  return body;
}

export async function pollAnalysis(
  analysisId: string,
  token?: string
): Promise<PollAnalysisResponse> {
  const res = await apiFetch(`/analyses/${analysisId}`, undefined, token);
  return res.json();
}

/** Stateless analyze (debug / fallback). Prefer analyzePortfolio for persisted flows. */
export async function quickAnalyze(
  holdings: HoldingInput[],
  monteCarlo: boolean,
  token?: string,
  scenarioOptions?: ScenarioOptions
): Promise<AnalysisResult> {
  const res = await apiFetch(
    "/analyze",
    {
      method: "POST",
      body: JSON.stringify({
        holdings,
        monte_carlo: monteCarlo,
        scenario_options: scenarioOptions,
      }),
    },
    token
  );
  return res.json();
}

export async function createCheckout(token?: string): Promise<{ url: string | null; message: string }> {
  const res = await apiFetch("/billing/checkout", { method: "POST" }, token);
  return res.json();
}

export function sleep(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export async function pollUntilComplete(
  analysisId: string,
  options: { intervalMs?: number; timeoutMs?: number; token?: string } = {}
): Promise<AnalysisResult> {
  const { intervalMs = 2000, timeoutMs = 120000, token } = options;
  const start = Date.now();

  while (Date.now() - start < timeoutMs) {
    const status = await pollAnalysis(analysisId, token);
    if (status.status === "completed" && status.result) {
      return status.result;
    }
    if (status.status === "failed") {
      throw new Error(status.error_message || "Analysis job failed");
    }
    await sleep(intervalMs);
  }
  throw new Error("Analysis timed out");
}
