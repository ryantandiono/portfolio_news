"use client";

import { useMemo } from "react";
import type { AnalysisResult } from "@/lib/api";
import {
  formatScenarioLabel,
  scaleScenarioPct,
  type ScenarioCatalogItem,
  type ScenarioSelection,
} from "@/lib/scenarios";
import { Input } from "@/components/ui/Input";
import { SectionLabel } from "@/components/ui/SectionLabel";

type Props = {
  catalog: ScenarioCatalogItem[];
  selection: ScenarioSelection;
  onSelectionChange: (next: ScenarioSelection) => void;
  result: AnalysisResult;
};

export function ScenarioControls({ catalog, selection, onSelectionChange, result }: Props) {
  const scenarioRow = result.scenarios?.[0];
  const catalogItem = catalog.find((c) => c.id === selection.scenarioId) ?? catalog[0];

  const defaultShockPct = catalogItem?.default_shock_pct ?? -20;
  const serverDefaultPct =
    catalog.find((c) => c.id === scenarioRow?.scenario_id)?.default_shock_pct ?? defaultShockPct;

  const display = useMemo(() => {
    if (!scenarioRow) return null;
    const basePct = scenarioRow.portfolio_change_pct;
    const previewPct = scaleScenarioPct(basePct, selection.shockPct, serverDefaultPct);
    const label = formatScenarioLabel(selection.scenarioId, selection.shockPct);
    return { previewPct, label };
  }, [scenarioRow, selection.scenarioId, selection.shockPct, serverDefaultPct]);

  const handleScenarioChange = (scenarioId: string) => {
    const item = catalog.find((c) => c.id === scenarioId);
    onSelectionChange({
      scenarioId,
      shockPct: item?.default_shock_pct ?? selection.shockPct,
    });
  };

  if (!scenarioRow && (!result.scenarios || result.scenarios.length === 0)) {
    return null;
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end gap-4">
        <label className="min-w-[12rem] flex-1 space-y-1">
          <SectionLabel>Scenario</SectionLabel>
          <select
            className="w-full rounded-lg border border-white/10 bg-zinc-950/80 px-3 py-2 text-sm text-zinc-50 focus:border-white/25 focus:outline-none focus:ring-1 focus:ring-white/10"
            value={selection.scenarioId}
            onChange={(e) => handleScenarioChange(e.target.value)}
          >
            {catalog.map((c) => (
              <option key={c.id} value={c.id}>
                {c.label}
              </option>
            ))}
          </select>
        </label>
        <label className="w-32 space-y-1">
          <SectionLabel>Magnitude (%)</SectionLabel>
          <Input
            type="number"
            step="any"
            className="tabular-nums"
            value={selection.shockPct}
            onChange={(e) =>
              onSelectionChange({
                ...selection,
                shockPct: parseFloat(e.target.value) || 0,
              })
            }
          />
        </label>
      </div>

      {display && (
        <div className="rounded-lg border border-white/10 bg-zinc-950/50 px-4 py-4">
          <p className="text-sm text-zinc-400">{display.label}</p>
          <p
            className={`mt-1 font-mono text-2xl font-semibold tabular-nums ${
              display.previewPct >= 0 ? "text-emerald-400" : "text-red-400"
            }`}
          >
            {display.previewPct >= 0 ? "+" : ""}
            {display.previewPct.toFixed(2)}%
          </p>
          <p className="mt-1 text-xs text-zinc-500">
            Portfolio impact under selected shock (preview scales linearly until you run analysis
            again).
          </p>
        </div>
      )}
    </div>
  );
}

export type { ScenarioSelection };
