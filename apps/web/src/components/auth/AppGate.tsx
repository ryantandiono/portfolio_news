"use client";

import { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Card } from "@/components/ui/Card";
import { SectionLabel } from "@/components/ui/SectionLabel";

const STORAGE_KEY = "portfolio_app_unlocked";
const PASSWORD_ENV = process.env.NEXT_PUBLIC_APP_PASSWORD ?? "094969";

export function isAppUnlocked(): boolean {
  if (typeof window === "undefined") return false;
  return sessionStorage.getItem(STORAGE_KEY) === "true";
}

export function getAppPasswordHeader(): string | undefined {
  if (typeof window === "undefined") return undefined;
  if (!isAppUnlocked()) return undefined;
  return PASSWORD_ENV || undefined;
}

type Props = { children: React.ReactNode };

export function AppGate({ children }: Props) {
  const [unlocked, setUnlocked] = useState(false);
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [hydrated, setHydrated] = useState(false);

  useEffect(() => {
    setUnlocked(isAppUnlocked());
    setHydrated(true);
  }, []);

  const submit = useCallback(
    (e: React.FormEvent) => {
      e.preventDefault();
      if (password === PASSWORD_ENV) {
        sessionStorage.setItem(STORAGE_KEY, "true");
        setUnlocked(true);
        setError(null);
      } else {
        setError("Incorrect password.");
      }
    },
    [password]
  );

  if (!hydrated) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center text-zinc-500">
        Loading…
      </div>
    );
  }

  if (!unlocked) {
    return (
      <div className="flex min-h-[70vh] items-center justify-center px-4">
        <Card className="w-full max-w-md space-y-4">
          <SectionLabel>Private access</SectionLabel>
          <h1 className="text-xl font-semibold text-zinc-50">Portfolio Analyzer</h1>
          <p className="text-sm text-zinc-400">Enter your password to continue.</p>
          <form onSubmit={submit} className="space-y-3">
            <Input
              type="password"
              placeholder="Password"
              value={password}
              onChange={(e) => {
                setPassword(e.target.value);
                setError(null);
              }}
              autoFocus
            />
            {error && (
              <p className="text-sm text-red-400" role="alert">
                {error}
              </p>
            )}
            <Button type="submit" variant="primary" className="w-full">
              Unlock
            </Button>
          </form>
        </Card>
      </div>
    );
  }

  return <>{children}</>;
}
