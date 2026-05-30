import Link from "next/link";
import { buttonClassName } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";

export function BottomCta() {
  return (
    <section className="border-t border-white/5 py-16">
      <Card className="p-8 text-center">
        <h2 className="text-xl font-semibold tracking-tight text-zinc-50 md:text-2xl">
          Ready to analyze your portfolio?
        </h2>
        <p className="mx-auto mt-3 max-w-md text-sm text-zinc-400">
          Add holdings, run analysis, and review correlation and scenario impact in one place.
        </p>
        <Link
          href="/dashboard"
          className={buttonClassName("primary", "mt-8 inline-flex uppercase tracking-wide")}
        >
          Open dashboard
        </Link>
      </Card>
    </section>
  );
}
