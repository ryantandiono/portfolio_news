"use client";

import { SUPPORTED_CURRENCIES } from "@/lib/currencies";

type Props = {
  value: string;
  onChange: (code: string) => void;
  disabled?: boolean;
  className?: string;
};

export function CurrencySelect({ value, onChange, disabled, className = "" }: Props) {
  return (
    <select
      value={value || "USD"}
      disabled={disabled}
      onChange={(e) => onChange(e.target.value)}
      className={`w-full rounded-lg border border-white/10 bg-zinc-950/80 px-3 py-2.5 text-sm text-zinc-100 focus:border-white/20 focus:outline-none focus:ring-1 focus:ring-white/10 disabled:opacity-50 ${className}`}
      aria-label="Currency"
    >
      {SUPPORTED_CURRENCIES.map((c) => (
        <option key={c.code} value={c.code} className="bg-zinc-900">
          {c.code}
        </option>
      ))}
    </select>
  );
}
