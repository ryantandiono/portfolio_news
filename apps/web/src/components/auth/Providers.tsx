"use client";

import { AppGate } from "@/components/auth/AppGate";

export function Providers({ children }: { children: React.ReactNode }) {
  return <AppGate>{children}</AppGate>;
}
