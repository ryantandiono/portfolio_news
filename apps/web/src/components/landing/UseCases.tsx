import { Card } from "@/components/ui/Card";
import { SectionLabel } from "@/components/ui/SectionLabel";

const USE_CASES = [
  {
    title: "Multi-asset retail portfolio",
    description:
      "Blend US equities, crypto, and regional listings in one holdings table—quantities in native lots, values in USD.",
  },
  {
    title: "Pre-trade risk check",
    description:
      "Model a proposed allocation before execution and compare correlation and vol against your current book.",
  },
  {
    title: "Weekly risk review",
    description:
      "Export-ready KPIs and scenario deltas for a standing Monday morning risk standup.",
  },
];

export function UseCases() {
  return (
    <section className="space-y-8 py-12">
      <SectionLabel>Use cases</SectionLabel>
      <h2 className="text-2xl font-semibold tracking-tight text-zinc-50 md:text-3xl">
        Built for how you actually manage risk
      </h2>
      <div className="grid gap-4 md:grid-cols-3">
        {USE_CASES.map((u) => (
          <Card key={u.title} className="space-y-2">
            <h3 className="font-medium text-zinc-50">{u.title}</h3>
            <p className="text-sm leading-relaxed text-zinc-400">{u.description}</p>
          </Card>
        ))}
      </div>
    </section>
  );
}
