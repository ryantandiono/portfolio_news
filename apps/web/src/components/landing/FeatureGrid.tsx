import { Card } from "@/components/ui/Card";
import { SectionLabel } from "@/components/ui/SectionLabel";

const FEATURES = [
  {
    title: "Correlation matrix",
    description:
      "Surface hidden concentration risk across equities, ETFs, and crypto with a full pairwise correlation view.",
  },
  {
    title: "Volatility analytics",
    description:
      "Annualized portfolio volatility and per-asset contribution—updated from live market data on every run.",
  },
  {
    title: "Monte Carlo paths",
    description:
      "Project portfolio value bands across horizons with P10 / P50 / P90 fan charts for planning scenarios.",
  },
  {
    title: "Scenario stress",
    description:
      "Run predefined macro shocks and see estimated portfolio impact before you adjust exposure.",
  },
];

export function FeatureGrid() {
  return (
    <section className="space-y-8 py-12">
      <SectionLabel>Features</SectionLabel>
      <h2 className="text-2xl font-semibold tracking-tight text-zinc-50 md:text-3xl">
        Everything you need for a weekly risk review
      </h2>
      <div className="grid gap-4 md:grid-cols-2">
        {FEATURES.map((f) => (
          <Card key={f.title} className="space-y-2">
            <h3 className="font-medium text-zinc-50">{f.title}</h3>
            <p className="text-sm leading-relaxed text-zinc-400">{f.description}</p>
          </Card>
        ))}
      </div>
    </section>
  );
}
