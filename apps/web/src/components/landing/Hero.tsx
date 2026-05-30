import Link from "next/link";
import { buttonClassName } from "@/components/ui/Button";

export function Hero() {
  return (
    <section className="space-y-8 py-16 md:py-24">
      <p className="text-xs font-medium uppercase tracking-[0.2em] text-zinc-500">
        Institutional risk analytics
      </p>
      <h1 className="max-w-4xl text-4xl font-bold uppercase leading-[1.05] tracking-tight text-zinc-50 md:text-6xl md:tracking-tighter">
        Portfolio risk, verified
      </h1>
      <p className="max-w-2xl text-lg leading-relaxed text-zinc-400">
        Measure allocation drift, correlation clusters, and tail scenarios before you
        rebalance. Built for multi-asset portfolios that need clarity—not another spreadsheet.
      </p>
      <div className="flex flex-wrap gap-3">
        <Link
          href="/dashboard"
          className={buttonClassName("primary", "px-8 py-3 text-sm uppercase tracking-wide")}
        >
          Open dashboard
        </Link>
        <Link
          href="/pricing"
          className={buttonClassName("secondary", "px-8 py-3 text-sm uppercase tracking-wide")}
        >
          View pricing
        </Link>
      </div>
    </section>
  );
}
