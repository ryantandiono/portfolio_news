"use client";

import { useState } from "react";
import { createCheckout } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { SectionLabel } from "@/components/ui/SectionLabel";

export default function AccountPage() {
  const [message, setMessage] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleUpgrade = async () => {
    setLoading(true);
    setMessage(null);
    try {
      const res = await createCheckout();
      if (res.url) {
        window.location.href = res.url;
      } else {
        setMessage(res.message);
      }
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Checkout failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-md mx-auto space-y-6 py-8">
      <div>
        <SectionLabel>Account</SectionLabel>
        <h1 className="mt-2 text-2xl font-semibold text-zinc-50">Billing & plan</h1>
      </div>

      <Card className="space-y-4 p-6">
        <p className="text-sm text-zinc-500 leading-relaxed">
          Connect Clerk for production sign-in. With <code className="font-mono text-xs text-zinc-400">AUTH_DISABLED=true</code> on
          the API, local dev uses a built-in Pro user automatically.
        </p>
        <Button variant="primary" onClick={handleUpgrade} disabled={loading} className="w-full justify-center">
          {loading ? "Loading…" : "Upgrade to Pro (Stripe)"}
        </Button>
        {message && <p className="text-sm text-zinc-400">{message}</p>}
      </Card>
    </div>
  );
}
