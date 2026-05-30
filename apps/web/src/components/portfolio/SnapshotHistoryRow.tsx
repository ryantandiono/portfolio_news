"use client";

import { useMemo, useState } from "react";
import { AllocationPieChart } from "@/components/charts/AllocationPieChart";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import {
  deletePortfolioSnapshot,
  type DistributionSnapshot,
  type HoldingInput,
  type PortfolioSnapshotListItem,
} from "@/lib/api";

type Props = {
  snapshot: PortfolioSnapshotListItem;
  portfolioId: string;
  onDeleted: (snapshotId: string) => void;
};

function pieDataFromDistribution(dist: DistributionSnapshot | null | undefined) {
  if (!dist?.assets) return [];
  return Object.entries(dist.assets).map(([name, a]) => ({
    name,
    value: Math.round(a.weight * 1000) / 10,
  }));
}

export function SnapshotHistoryRow({ snapshot, portfolioId, onDeleted }: Props) {
  const [expanded, setExpanded] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const pieData = useMemo(
    () => pieDataFromDistribution(snapshot.distribution),
    [snapshot.distribution]
  );

  const savedLabel = new Date(snapshot.saved_at).toLocaleString();

  async function handleDelete() {
    const ok = window.confirm(`Delete snapshot v${snapshot.version}?`);
    if (!ok) return;

    setDeleting(true);
    setDeleteError(null);
    try {
      await deletePortfolioSnapshot(portfolioId, snapshot.id);
      onDeleted(snapshot.id);
    } catch (e) {
      setDeleteError(e instanceof Error ? e.message : "Failed to delete snapshot");
    } finally {
      setDeleting(false);
    }
  }

  return (
    <Card className="space-y-0 overflow-hidden p-0">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/5 px-5 py-4">
        <div>
          <h2 className="text-base font-medium text-zinc-50">
            v{snapshot.version} — {snapshot.name}
          </h2>
          <p className="text-sm text-zinc-500">
            {savedLabel} · {snapshot.holding_count} holding
            {snapshot.holding_count === 1 ? "" : "s"}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button
            type="button"
            variant="danger"
            disabled={deleting}
            onClick={() => void handleDelete()}
          >
            {deleting ? "Deleting…" : "Delete"}
          </Button>
          <Button
            type="button"
            variant="secondary"
            onClick={() => setExpanded((v) => !v)}
            aria-expanded={expanded}
          >
            {expanded ? "Hide details" : "Show details"}
          </Button>
        </div>
      </div>

      {deleteError && (
        <p className="px-5 py-2 text-sm text-red-400" role="alert">
          {deleteError}
        </p>
      )}

      <div className="overflow-x-auto px-5 py-4">
        <table className="w-full text-sm">
          <thead className="text-xs uppercase tracking-wider text-zinc-500">
            <tr>
              <th className="p-2 text-left">Ticker</th>
              <th className="p-2 text-right">Quantity</th>
              <th className="p-2 text-left">Currency</th>
              <th className="p-2 text-left">News query</th>
            </tr>
          </thead>
          <tbody>
            {snapshot.holdings.map((h: HoldingInput) => (
              <tr key={h.ticker} className="border-t border-white/5">
                <td className="p-2 font-mono text-zinc-200">{h.ticker}</td>
                <td className="p-2 text-right font-mono tabular-nums text-zinc-300">
                  {h.quantity}
                </td>
                <td className="p-2 text-zinc-400">{h.currency}</td>
                <td className="p-2 text-zinc-500">{h.name || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {expanded && (
        <div className="space-y-4 border-t border-white/5 px-5 py-4">
          {snapshot.distribution ? (
            <>
              <div className="grid gap-4 md:grid-cols-2">
                <div>
                  <p className="text-xs font-medium uppercase tracking-wider text-zinc-500">
                    Total value
                  </p>
                  <p className="font-mono text-xl font-semibold tabular-nums text-zinc-50">
                    ${snapshot.distribution.total_usd.toLocaleString()}
                  </p>
                </div>
                <div>
                  <p className="text-xs font-medium uppercase tracking-wider text-zinc-500">
                    Annualized volatility
                  </p>
                  <p className="font-mono text-xl font-semibold tabular-nums text-zinc-50">
                    {snapshot.distribution.volatility_pct != null
                      ? `${snapshot.distribution.volatility_pct}%`
                      : "—"}
                  </p>
                  {snapshot.distribution.volatility_pct == null && (
                    <p className="mt-1 text-xs text-zinc-500">
                      Run analysis on the dashboard, then save again to capture volatility.
                    </p>
                  )}
                </div>
              </div>

              {pieData.length > 0 ? (
                <div>
                  <h3 className="mb-3 text-sm font-medium text-zinc-300">Asset distribution</h3>
                  <AllocationPieChart data={pieData} />
                </div>
              ) : (
                <p className="text-sm text-zinc-500">
                  No allocation weights saved. Run analysis on the dashboard, then save again.
                </p>
              )}
            </>
          ) : (
            <p className="text-sm text-zinc-500">
              No metrics saved for this snapshot. Run analysis on the dashboard, then save again
              to capture total value, volatility, and allocation.
            </p>
          )}
        </div>
      )}
    </Card>
  );
}
