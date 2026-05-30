import Link from "next/link";
import { Hero } from "@/components/landing/Hero";
import { FeatureGrid } from "@/components/landing/FeatureGrid";
import { UseCases } from "@/components/landing/UseCases";
import { buttonClassName } from "@/components/ui/Button";
import { SectionLabel } from "@/components/ui/SectionLabel";

export default function HomePage() {
  return (
    <div className="space-y-4">
      <Hero />
      <FeatureGrid />
      <UseCases />
      <section className="rounded-xl border border-white/10 bg-zinc-900/40 px-8 py-12 text-center backdrop-blur-sm">
        <SectionLabel className="mb-4">Get started</SectionLabel>
        <h2 className="mb-3 text-2xl font-semibold tracking-tight text-zinc-50">
          Run your first analysis in minutes
        </h2>
        <p className="mx-auto mb-6 max-w-lg text-sm text-zinc-400">
          Add tickers, lot quantities, and optional news queries—then see correlation, volatility,
          and scenario impact in one dashboard.
        </p>
        <Link
          href="/dashboard"
          className={buttonClassName("primary", "px-8 py-3 uppercase tracking-wide")}
        >
          Open dashboard
        </Link>
      </section>
    </div>
  );
}
