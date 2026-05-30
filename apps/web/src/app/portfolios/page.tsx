"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { SnapshotHistoryRow } from "@/components/portfolio/SnapshotHistoryRow";
import { Card } from "@/components/ui/Card";
import { SectionLabel } from "@/components/ui/SectionLabel";
import { listPortfolioSnapshots, listPortfolios, type PortfolioSnapshotListItem } from "@/lib/api";

export default function PortfoliosHistoryPage() {
  const [snapshots, setSnapshots] = useState<PortfolioSnapshotListItem[]>([]);
  const [portfolioId, setPortfolioId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const portfolios = await listPortfolios();
      if (portfolios.length === 0) {
        setError("No portfolio yet. Save holdings on the dashboard first.");
        return;
      }
      const pid = portfolios[0].id;
      setPortfolioId(pid);
      const list = await listPortfolioSnapshots(pid);
      setSnapshots(list);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load history");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) {
    return (
      <div className="flex items-center justify-center gap-3 py-16 text-zinc-400">
        <span className="h-5 w-5 animate-spin rounded-full border-2 border-zinc-600 border-t-zinc-50" />
        Loading portfolio history…
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl space-y-8">
      <header className="space-y-2">
        <SectionLabel>Archive</SectionLabel>
        <h1 className="text-2xl font-bold tracking-tight text-zinc-50">Portfolio history</h1>
        <p className="text-sm text-zinc-400">
          Each <strong className="font-medium text-zinc-300">Save portfolio</strong> on the dashboard
          creates a new snapshot.{" "}
          <Link href="/dashboard" className="text-zinc-200 underline hover:text-zinc-50">
            Back to dashboard
          </Link>
        </p>
      </header>

      {error && (
        <p className="text-sm text-red-400" role="alert">
          {error}
        </p>
      )}

      {snapshots.length === 0 && !error && (
        <Card className="text-sm text-zinc-400">
          No snapshots yet. Open the dashboard, edit holdings, and click Save portfolio.
        </Card>
      )}

      {snapshots.length > 0 && (
        <div className="space-y-4">
          {snapshots.map((snapshot) => (
            <SnapshotHistoryRow
              key={snapshot.id}
              snapshot={snapshot}
              portfolioId={portfolioId!}
              onDeleted={(id) => setSnapshots((prev) => prev.filter((s) => s.id !== id))}
            />
          ))}
        </div>
      )}
    </div>
  );
}
