"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { PortfolioForm } from "@/components/portfolio/PortfolioForm";
import { ResultsDashboard } from "@/components/portfolio/ResultsDashboard";
import { Button } from "@/components/ui/Button";
import { SectionLabel } from "@/components/ui/SectionLabel";
import {
  ApiError,
  analyzePortfolio,
  checkApiHealth,
  createPortfolio,
  fetchScenarioCatalog,
  listPortfolios,
  pollUntilComplete,
  fetchEmailMacroReport,
  updatePortfolio,
  type AnalysisResult,
  type DistributionSnapshot,
  type HoldingInput,
  type Portfolio,
} from "@/lib/api";
import type { ScenarioSelection } from "@/lib/scenarios";
import {
  buildScenarioOptions,
  FALLBACK_CATALOG,
  type ScenarioCatalogItem,
} from "@/lib/scenarios";

function distributionFromResult(result: AnalysisResult | null): DistributionSnapshot | undefined {
  if (!result) return undefined;
  const assets: DistributionSnapshot["assets"] = {};
  for (const [ticker, a] of Object.entries(result.assets)) {
    assets[ticker] = { weight: a.weight, mtm_usd: a.mtm_usd, price: a.price };
  }
  return {
    total_usd: result.total_usd,
    volatility_pct: result.risk_metrics.volatility_pct,
    assets,
  };
}

async function syncPortfolioHoldings(
  portfolio: Portfolio,
  name: string,
  nextHoldings: HoldingInput[]
): Promise<Portfolio> {
  return updatePortfolio(portfolio.id, name, nextHoldings, undefined, undefined, {
    createSnapshot: false,
  });
}

export default function DashboardPage() {
  const [portfolio, setPortfolio] = useState<Portfolio | null>(null);
  const [portfolioName, setPortfolioName] = useState("My Portfolio");
  const [holdings, setHoldings] = useState<HoldingInput[]>([]);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [monteCarloBlocked, setMonteCarloBlocked] = useState(false);
  const [loading, setLoading] = useState(false);
  const [loadingMessage, setLoadingMessage] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [savedAt, setSavedAt] = useState<Date | null>(null);
  const [apiOnline, setApiOnline] = useState<boolean | null>(null);
  const [initError, setInitError] = useState<string | null>(null);
  const [scenarioCatalog, setScenarioCatalog] = useState<ScenarioCatalogItem[]>(FALLBACK_CATALOG);
  const [scenarioSelection, setScenarioSelection] = useState<ScenarioSelection>({
    scenarioId: "us_equity_crash",
    shockPct: -20,
  });
  const [emailLoading, setEmailLoading] = useState(false);
  const [emailSuccess, setEmailSuccess] = useState<string | null>(null);

  const loadPortfolio = useCallback(async () => {
    const list = await listPortfolios();
    if (list.length > 0) {
      const p = list[0];
      setPortfolio(p);
      setPortfolioName(p.name);
      setHoldings(p.holdings);
      return;
    }
    const created = await createPortfolio("My Portfolio", [
      { ticker: "BTC-USD", quantity: 0.1, currency: "USD", name: "Bitcoin" },
      { ticker: "URA", quantity: 10, currency: "USD", name: "Uranium ETF" },
    ]);
    setPortfolio(created);
    setPortfolioName(created.name);
    setHoldings(created.holdings);
  }, []);

  useEffect(() => {
    checkApiHealth().then(setApiOnline);
    loadPortfolio().catch((e) => {
      setInitError(e instanceof Error ? e.message : "Failed to load portfolio");
    });
    fetchScenarioCatalog().then((catalog) => {
      if (catalog.length === 0) return;
      setScenarioCatalog(catalog);
      const first = catalog[0];
      setScenarioSelection({
        scenarioId: first.id,
        shockPct: first.default_shock_pct,
      });
    });
  }, [loadPortfolio]);

  const handleSave = async (nextHoldings: HoldingInput[]) => {
    if (!portfolio) return;
    setSaving(true);
    setError(null);
    try {
      const updated = await updatePortfolio(
        portfolio.id,
        portfolioName,
        nextHoldings,
        undefined,
        distributionFromResult(result),
        { createSnapshot: true }
      );
      setPortfolio(updated);
      setHoldings(updated.holdings);
      setSavedAt(new Date());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Save failed");
    } finally {
      setSaving(false);
    }
  };

  const handleRunAnalysis = async (nextHoldings: HoldingInput[]) => {
    if (!portfolio) return;
    setLoading(true);
    setLoadingMessage("Running risk analysis…");
    setError(null);
    setMonteCarloBlocked(false);
    setResult(null);
    try {
      await syncPortfolioHoldings(portfolio, portfolioName, nextHoldings);
      const response = await analyzePortfolio(portfolio.id, {
        monte_carlo: false,
        scenario_options: buildScenarioOptions(
          scenarioSelection.scenarioId,
          scenarioSelection.shockPct
        ),
      });
      if (response.status === "completed" && response.result) {
        setResult(response.result);
        setHoldings(nextHoldings);
        setSavedAt(new Date());
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Analysis failed");
    } finally {
      setLoading(false);
      setLoadingMessage(null);
    }
  };

  const handleRunMonteCarlo = async (nextHoldings: HoldingInput[]) => {
    if (!portfolio) return;
    setLoading(true);
    setLoadingMessage("Running Monte Carlo simulation (this may take a minute)…");
    setError(null);
    setMonteCarloBlocked(false);
    setResult(null);
    try {
      await syncPortfolioHoldings(portfolio, portfolioName, nextHoldings);
      const response = await analyzePortfolio(portfolio.id, { monte_carlo: true });
      if (response.status === "pending") {
        setLoadingMessage("Polling for Monte Carlo results…");
        const finalResult = await pollUntilComplete(response.analysis_id);
        setResult(finalResult);
        setHoldings(nextHoldings);
        setSavedAt(new Date());
      } else if (response.result) {
        setResult(response.result);
      }
    } catch (e) {
      if (e instanceof ApiError && e.status === 403) {
        setMonteCarloBlocked(true);
        setError("Monte Carlo requires Pro.");
      } else {
        setError(e instanceof Error ? e.message : "Monte Carlo failed");
      }
    } finally {
      setLoading(false);
      setLoadingMessage(null);
    }
  };

  const handleEmailReport = async (nextHoldings: HoldingInput[]) => {
    if (!portfolio) return;
    setEmailLoading(true);
    setEmailSuccess(null);
    setError(null);
    try {
      const res = await fetchEmailMacroReport(nextHoldings, portfolio.id);
      setEmailSuccess(`Macro report sent to ${res.recipient}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Email report failed");
    } finally {
      setEmailLoading(false);
    }
  };

  if (initError) {
    return (
      <p className="text-red-400" role="alert">
        {initError}. Is the API running? Try <code className="font-mono text-sm">make api</code>.
      </p>
    );
  }

  if (!portfolio) {
    return (
      <div className="flex items-center justify-center gap-3 py-16 text-zinc-400">
        <span className="h-5 w-5 animate-spin rounded-full border-2 border-zinc-600 border-t-zinc-50" />
        Loading portfolio…
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl space-y-8">
      <header className="space-y-2">
        <SectionLabel>Risk desk</SectionLabel>
        <h1 className="text-2xl font-bold tracking-tight text-zinc-50">Portfolio dashboard</h1>
        <p className="text-sm text-zinc-400">
          Holdings are saved to the database. Run analysis for risk metrics; Monte Carlo runs asynchronously.
        </p>
      </header>

      {apiOnline === false && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-sm text-amber-100">
          API unreachable at localhost:8000. Run <code className="font-mono text-xs">make api</code>.
        </div>
      )}

      <div className="space-y-2">
        <label className="block text-xs font-medium uppercase tracking-wider text-zinc-500">
          Portfolio name
        </label>
        <input
          className="w-full max-w-md rounded-lg border border-white/10 bg-zinc-950/80 px-3 py-2.5 text-sm text-zinc-100"
          value={portfolioName}
          onChange={(e) => setPortfolioName(e.target.value)}
        />
        {savedAt && (
          <p className="text-xs text-zinc-500">Last saved {savedAt.toLocaleTimeString()}</p>
        )}
      </div>

      <PortfolioForm
        holdings={holdings}
        loading={loading}
        saving={saving}
        isPro
        onSave={handleSave}
        onRunAnalysis={handleRunAnalysis}
        onRunMonteCarlo={handleRunMonteCarlo}
        onEmailReport={handleEmailReport}
        emailLoading={emailLoading}
      />

      {emailSuccess && (
        <p className="text-sm text-emerald-400" role="status">
          {emailSuccess}
        </p>
      )}

      {error && (
        <div
          className="rounded-lg border border-red-500/30 bg-red-950/30 px-4 py-3 text-sm text-red-300"
          role="alert"
        >
          {error}
          {monteCarloBlocked && (
            <>
              {" "}
              <Link href="/pricing" className="underline hover:text-red-200">
                View pricing
              </Link>
            </>
          )}
        </div>
      )}

      {loading && loadingMessage && (
        <div className="flex items-center justify-center gap-3 py-8 text-sm text-zinc-400">
          <span className="inline-block h-5 w-5 animate-spin rounded-full border-2 border-zinc-600 border-t-zinc-50" />
          {loadingMessage}
        </div>
      )}

      {result && !loading && (
        <ResultsDashboard
          result={result}
          scenarioCatalog={scenarioCatalog}
          scenarioSelection={scenarioSelection}
          onScenarioSelectionChange={setScenarioSelection}
        />
      )}
    </div>
  );
}
