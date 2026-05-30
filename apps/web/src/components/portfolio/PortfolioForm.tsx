"use client";

import { useEffect, useState } from "react";
import type { HoldingInput } from "@/lib/api";
import { fetchSymbolMeta } from "@/lib/api";
import { defaultCurrencyForTicker, normalizeCurrency } from "@/lib/currencies";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { CurrencySelect } from "@/components/portfolio/CurrencySelect";
import { TickerCombobox } from "@/components/portfolio/TickerCombobox";
import { Card } from "@/components/ui/Card";
import { SectionLabel } from "@/components/ui/SectionLabel";

const DEFAULT_HOLDING: HoldingInput = {
  ticker: "",
  quantity: 0,
  currency: "USD",
  name: "",
};

type Row = HoldingInput & { id: string };

function createRow(holding: Partial<HoldingInput> = {}): Row {
  return { ...DEFAULT_HOLDING, ...holding, id: crypto.randomUUID() };
}

function holdingsToRows(holdings: HoldingInput[]): Row[] {
  return holdings.map((h) => createRow(h));
}

type Props = {
  holdings: HoldingInput[];
  loading: boolean;
  saving?: boolean;
  isPro?: boolean;
  onSave: (holdings: HoldingInput[]) => void;
  onRunAnalysis: (holdings: HoldingInput[]) => void;
  onRunMonteCarlo: (holdings: HoldingInput[]) => void;
  onEmailReport?: (holdings: HoldingInput[]) => void;
  emailLoading?: boolean;
};

export function PortfolioForm({
  holdings,
  loading,
  saving = false,
  isPro = true,
  onSave,
  onRunAnalysis,
  onRunMonteCarlo,
  onEmailReport,
  emailLoading = false,
}: Props) {
  const [rows, setRows] = useState<Row[]>(() => holdingsToRows(holdings));
  const [validationError, setValidationError] = useState<string | null>(null);

  useEffect(() => {
    setRows(holdingsToRows(holdings));
  }, [holdings]);

  const update = (id: string, field: keyof HoldingInput, value: string | number) => {
    setRows((prev) => prev.map((r) => (r.id === id ? { ...r, [field]: value } : r)));
    setValidationError(null);
  };

  const addRow = () => setRows((prev) => [...prev, createRow()]);

  const removeRow = (id: string) => {
    setRows((prev) => (prev.length <= 1 ? prev : prev.filter((r) => r.id !== id)));
    setValidationError(null);
  };

  const validate = (): HoldingInput[] | null => {
    const valid = rows.filter((r) => r.ticker.trim() && r.quantity > 0);
    if (valid.length === 0) {
      setValidationError("Add at least one holding with a ticker and lot quantity greater than zero.");
      return null;
    }
    const incomplete = rows.some((r) => r.ticker.trim() && r.quantity <= 0);
    if (incomplete) {
      setValidationError("Each row with a ticker must have a lot quantity greater than zero.");
      return null;
    }
    return valid.map(({ id: _id, ...h }) => ({
      ...h,
      ticker: h.ticker.trim().toUpperCase(),
      currency: normalizeCurrency(h.currency),
    }));
  };

  const gridCols =
    "md:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_100px_minmax(0,1.5fr)_auto]";

  const busy = loading || saving || emailLoading;

  return (
    <div className="space-y-4">
      <Card className="space-y-4">
        <SectionLabel>Holdings</SectionLabel>

        <div
          className={`hidden gap-2 text-xs font-medium uppercase tracking-wider text-zinc-500 ${gridCols} md:grid`}
        >
          <span>Ticker</span>
          <span>Lot quantity</span>
          <span>Currency</span>
          <span>News query</span>
          <span className="sr-only">Remove</span>
        </div>

        <div className="space-y-3">
          {rows.map((row) => (
            <div
              key={row.id}
              className={`grid grid-cols-1 gap-2 border-b border-white/5 pb-3 last:border-0 last:pb-0 ${gridCols} md:items-center md:border-0 md:pb-0`}
            >
              <label className="space-y-1 md:contents">
                <span className="text-xs text-zinc-500 md:hidden">Ticker</span>
                <TickerCombobox
                  value={row.ticker}
                  disabled={busy}
                  onChange={(ticker) => update(row.id, "ticker", ticker)}
                  onSelectSuggestion={(item) => {
                    if (!row.name?.trim() && item.short_name) {
                      update(row.id, "name", item.short_name);
                    }
                    void fetchSymbolMeta(item.symbol).then((meta) => {
                      setRows((prev) =>
                        prev.map((r) =>
                          r.id === row.id
                            ? { ...r, currency: normalizeCurrency(meta.currency) }
                            : r
                        )
                      );
                    });
                  }}
                />
              </label>
              <label className="space-y-1 md:contents">
                <span className="text-xs text-zinc-500 md:hidden">Lot quantity</span>
                <Input
                  className="tabular-nums"
                  type="number"
                  step="any"
                  min={0}
                  placeholder="Lot quantity"
                  value={row.quantity || ""}
                  onChange={(e) => update(row.id, "quantity", parseFloat(e.target.value) || 0)}
                />
              </label>
              <label className="space-y-1 md:contents">
                <span className="text-xs text-zinc-500 md:hidden">Currency</span>
                <CurrencySelect
                  value={row.currency || defaultCurrencyForTicker(row.ticker)}
                  disabled={busy}
                  onChange={(code) => update(row.id, "currency", code)}
                />
              </label>
              <label className="space-y-1 md:contents">
                <span className="text-xs text-zinc-500 md:hidden">News query</span>
                <Input
                  placeholder="News query (company name)"
                  value={row.name || ""}
                  onChange={(e) => update(row.id, "name", e.target.value)}
                />
              </label>
              <div className="flex justify-end md:justify-center">
                <Button
                  type="button"
                  variant="danger"
                  disabled={rows.length <= 1 || busy}
                  onClick={() => removeRow(row.id)}
                  aria-label="Remove row"
                  className="px-2 py-1 text-lg leading-none"
                >
                  ×
                </Button>
              </div>
            </div>
          ))}
        </div>

        <Button type="button" variant="ghost" onClick={addRow} disabled={busy} className="px-0">
          + Add holding
        </Button>

        {validationError && (
          <p className="text-sm text-red-400" role="alert">
            {validationError}
          </p>
        )}

        <div className="flex flex-wrap gap-3 pt-2 border-t border-white/5">
          <Button
            type="button"
            variant="secondary"
            disabled={busy}
            onClick={() => {
              const v = validate();
              if (v) onSave(v);
            }}
          >
            {saving ? "Saving…" : "Save portfolio"}
          </Button>
          <Button
            type="button"
            variant="primary"
            disabled={busy}
            onClick={() => {
              const v = validate();
              if (v) onRunAnalysis(v);
            }}
          >
            {loading ? "Working…" : "Run analysis"}
          </Button>
          <Button
            type="button"
            variant="secondary"
            disabled={busy || !isPro}
            onClick={() => {
              const v = validate();
              if (v) onRunMonteCarlo(v);
            }}
          >
            Run Monte Carlo
          </Button>
          {onEmailReport && (
            <Button
              type="button"
              variant="secondary"
              disabled={busy}
              onClick={() => {
                const v = validate();
                if (v) onEmailReport(v);
              }}
            >
              {emailLoading ? "Sending email…" : "Email macro report"}
            </Button>
          )}
        </div>
      </Card>
    </div>
  );
}
