"use client";

import {
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Sector,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { AnalysisResult } from "@/lib/api";
import type { ScenarioCatalogItem, ScenarioSelection } from "@/lib/scenarios";
import { Card } from "@/components/ui/Card";
import { SectionLabel } from "@/components/ui/SectionLabel";
import { ScenarioControls } from "@/components/portfolio/ScenarioControls";

const PIE_COLORS = ["#fafafa", "#a1a1aa", "#71717a", "#52525b", "#3f3f46", "#27272a"];

function corrCellBg(value: number | undefined): string {
  if (value === undefined) return "transparent";
  const intensity = Math.min(Math.abs(value), 1);
  if (value >= 0) {
    return `rgba(250, 250, 250, ${intensity * 0.12})`;
  }
  return `rgba(161, 161, 170, ${intensity * 0.15})`;
}

function AllocationTooltip({
  active,
  payload,
}: {
  active?: boolean;
  payload?: Array<{ name: string; value: number }>;
}) {
  if (!active || !payload?.length) return null;
  const item = payload[0];
  return (
    <div
      className="rounded-lg border border-white/10 px-3 py-2 text-sm"
      style={{ background: "#18181b" }}
    >
      <p style={{ color: "#fafafa", margin: 0 }}>{item.name}</p>
      <p style={{ color: "#e4e4e7", margin: "4px 0 0" }}>{item.value}%</p>
    </div>
  );
}

type Props = {
  result: AnalysisResult;
  scenarioCatalog: ScenarioCatalogItem[];
  scenarioSelection: ScenarioSelection;
  onScenarioSelectionChange: (next: ScenarioSelection) => void;
};

export function ResultsDashboard({
  result,
  scenarioCatalog,
  scenarioSelection,
  onScenarioSelectionChange,
}: Props) {
  const pieData = Object.entries(result.assets).map(([ticker, a]) => ({
    name: ticker,
    value: Math.round(a.weight * 1000) / 10,
  }));

  const corr = result.risk_metrics.correlation_matrix;
  const tickers = Object.keys(corr);

  const mc = result.monte_carlo;
  const mcChart =
    mc?.years.map((y, i) => ({
      year: y,
      p10: mc.p10[i],
      p50: mc.p50[i],
      p90: mc.p90[i],
    })) ?? [];

  return (
    <div className="space-y-6">
      <section className="grid gap-4 md:grid-cols-2">
        <Card>
          <SectionLabel className="mb-2">Total value</SectionLabel>
          <p className="font-mono text-2xl font-semibold tabular-nums text-zinc-50">
            ${result.total_usd.toLocaleString()}
          </p>
        </Card>
        <Card>
          <SectionLabel className="mb-2">Annualized volatility</SectionLabel>
          <p className="font-mono text-2xl font-semibold tabular-nums text-zinc-50">
            {result.risk_metrics.volatility_pct}%
          </p>
        </Card>
      </section>

      {pieData.length > 0 && (
        <Card>
          <h2 className="mb-4 text-lg font-medium text-zinc-50">Allocation</h2>
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie
                data={pieData}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="50%"
                outerRadius={90}
                activeShape={(props: unknown) => {
                  const p = props as { outerRadius?: number };
                  return (
                    <Sector
                      {...(props as object)}
                      outerRadius={(p.outerRadius ?? 90) + 4}
                      stroke="#fafafa"
                      strokeWidth={2}
                    />
                  );
                }}
                label={({ name, value }) => (value > 5 ? `${name} ${value}%` : "")}
                labelLine={false}
              >
                {pieData.map((_, i) => (
                  <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} stroke="#050505" />
                ))}
              </Pie>
              <Tooltip content={<AllocationTooltip />} />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </Card>
      )}

      {tickers.length > 0 && (
        <Card className="overflow-hidden p-0">
          <div className="border-b border-white/10 px-5 py-4">
            <h2 className="text-lg font-medium text-zinc-50">Correlation matrix</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="sticky top-0 bg-zinc-900/95 text-xs uppercase tracking-wider text-zinc-500">
                <tr>
                  <th className="p-3 text-left font-medium" />
                  {tickers.map((t) => (
                    <th key={t} className="p-3 text-center font-mono font-medium">
                      {t}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {tickers.map((row, rowIdx) => (
                  <tr
                    key={row}
                    className={rowIdx % 2 === 0 ? "bg-zinc-950/50" : "bg-transparent"}
                  >
                    <td className="p-3 font-mono font-medium text-zinc-300">{row}</td>
                    {tickers.map((col) => {
                      const val = corr[row]?.[col];
                      return (
                        <td
                          key={col}
                          className="p-3 text-center font-mono tabular-nums text-zinc-300"
                          style={{ backgroundColor: corrCellBg(val) }}
                        >
                          {val?.toFixed(2) ?? "—"}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {mcChart.length > 0 && (
        <Card>
          <h2 className="mb-4 text-lg font-medium text-zinc-50">Monte Carlo projection</h2>
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={mcChart}>
              <XAxis dataKey="year" stroke="#71717a" tick={{ fill: "#a1a1aa" }} />
              <YAxis
                stroke="#71717a"
                tick={{ fill: "#a1a1aa" }}
                tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`}
              />
              <Tooltip
                contentStyle={{
                  background: "#18181b",
                  border: "1px solid rgba(255,255,255,0.1)",
                  borderRadius: "8px",
                }}
                formatter={(v: number) => `$${v.toLocaleString()}`}
              />
              <Legend />
              <Line type="monotone" dataKey="p10" stroke="#71717a" name="P10" dot={false} />
              <Line type="monotone" dataKey="p50" stroke="#fafafa" name="P50" dot={false} />
              <Line type="monotone" dataKey="p90" stroke="#a1a1aa" name="P90" dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </Card>
      )}

      {result.scenarios && result.scenarios.length > 0 && (
        <Card>
          <h2 className="mb-4 text-lg font-medium text-zinc-50">Scenario analysis</h2>
          <ScenarioControls
            catalog={scenarioCatalog}
            selection={scenarioSelection}
            onSelectionChange={onScenarioSelectionChange}
            result={result}
          />
        </Card>
      )}
    </div>
  );
}
