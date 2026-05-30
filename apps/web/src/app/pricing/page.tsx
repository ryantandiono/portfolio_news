import Link from "next/link";
import { buttonClassName } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { SectionLabel } from "@/components/ui/SectionLabel";

const FREE_FEATURES = [
  "5 analyses per month",
  "Correlation matrix & volatility",
  "Scenario stress tests",
  "Multi-currency holdings",
];

const PRO_FEATURES = [
  "Unlimited analyses",
  "Monte Carlo simulations",
  "Weekly email risk briefing",
  "AI news sentiment summaries",
];

export default function PricingPage() {
  return (
    <div className="mx-auto max-w-3xl space-y-12 py-8">
      <div className="text-center">
        <SectionLabel>Pricing</SectionLabel>
        <h1 className="mt-4 text-3xl font-semibold uppercase tracking-tight text-zinc-50 md:text-4xl">
          Simple, transparent plans
        </h1>
        <p className="mx-auto mt-4 max-w-md text-sm text-zinc-400">
          Start with core risk metrics for free. Upgrade when you need Monte Carlo paths and
          unlimited runs.
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card className="flex flex-col p-6">
          <h2 className="text-lg font-semibold text-zinc-50">Free</h2>
          <p className="mt-2 font-mono text-3xl font-semibold tabular-nums text-zinc-50">$0</p>
          <p className="mt-1 text-xs text-zinc-500">per month</p>
          <ul className="mt-6 flex-1 space-y-2 text-sm text-zinc-400">
            {FREE_FEATURES.map((f) => (
              <li key={f} className="flex gap-2">
                <span className="text-zinc-600">—</span>
                {f}
              </li>
            ))}
          </ul>
          <Link
            href="/dashboard"
            className={buttonClassName("secondary", "mt-8 w-full justify-center uppercase tracking-wide")}
          >
            Start free
          </Link>
        </Card>

        <Card className="flex flex-col border-white/20 p-6">
          <p className="mb-1 text-xs uppercase tracking-wider text-zinc-500">Recommended</p>
          <h2 className="text-lg font-semibold text-zinc-50">Pro</h2>
          <p className="mt-2 font-mono text-3xl font-semibold tabular-nums text-zinc-50">$X</p>
          <p className="mt-1 text-xs text-zinc-500">per month</p>
          <ul className="mt-6 flex-1 space-y-2 text-sm text-zinc-400">
            {PRO_FEATURES.map((f) => (
              <li key={f} className="flex gap-2">
                <span className="text-zinc-600">—</span>
                {f}
              </li>
            ))}
          </ul>
          <Link
            href="/account"
            className={buttonClassName("primary", "mt-8 w-full justify-center uppercase tracking-wide")}
          >
            Upgrade
          </Link>
        </Card>
      </div>

      <p className="text-center text-sm text-zinc-500">
        Questions?{" "}
        <Link href="/" className="text-zinc-400 underline hover:text-zinc-200">
          Back to home
        </Link>
      </p>
    </div>
  );
}
