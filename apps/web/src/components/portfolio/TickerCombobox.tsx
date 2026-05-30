"use client";

import { useCallback, useEffect, useId, useRef, useState } from "react";
import { searchSymbols, type SymbolSearchResult } from "@/lib/api";
import { Input } from "@/components/ui/Input";

type Props = {
  value: string;
  onChange: (ticker: string) => void;
  onSelectSymbol?: (symbol: string, shortName: string | null) => void;
  onSelectSuggestion?: (item: SymbolSearchResult) => void;
  disabled?: boolean;
  placeholder?: string;
  className?: string;
};

export function TickerCombobox({
  value,
  onChange,
  onSelectSymbol,
  onSelectSuggestion,
  disabled,
  placeholder = "Ticker",
  className = "",
}: Props) {
  const listId = useId();
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<SymbolSearchResult[]>([]);
  const [highlight, setHighlight] = useState(-1);
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  const fetchResults = useCallback(async (query: string) => {
    const q = query.trim();
    if (q.length < 1) {
      setResults([]);
      return;
    }
    setLoading(true);
    try {
      const items = await searchSymbols(q);
      setResults(items);
      setHighlight(items.length > 0 ? 0 : -1);
    } catch {
      setResults([]);
      setHighlight(-1);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current);
    if (!open || value.trim().length < 1) {
      setResults([]);
      return;
    }
    debounceRef.current = setTimeout(() => {
      void fetchResults(value);
    }, 300);
    return () => {
      if (debounceRef.current) clearTimeout(debounceRef.current);
    };
  }, [value, open, fetchResults]);

  useEffect(() => {
    const onDocClick = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  const select = (item: SymbolSearchResult) => {
    onChange(item.symbol);
    onSelectSymbol?.(item.symbol, item.short_name);
    onSelectSuggestion?.(item);
    setOpen(false);
    setResults([]);
    setHighlight(-1);
  };

  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Escape") {
      setOpen(false);
      return;
    }
    if (!open || results.length === 0) {
      if (e.key === "ArrowDown" && value.trim()) setOpen(true);
      return;
    }
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setHighlight((h) => (h + 1) % results.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setHighlight((h) => (h <= 0 ? results.length - 1 : h - 1));
    } else if (e.key === "Enter" && highlight >= 0 && highlight < results.length) {
      e.preventDefault();
      select(results[highlight]);
    }
  };

  return (
    <div ref={containerRef} className={`relative ${className}`}>
      <Input
        className="font-mono"
        placeholder={placeholder}
        value={value}
        disabled={disabled}
        autoComplete="off"
        role="combobox"
        aria-expanded={open}
        aria-controls={listId}
        aria-autocomplete="list"
        onFocus={() => setOpen(true)}
        onChange={(e) => {
          onChange(e.target.value);
          setOpen(true);
        }}
        onKeyDown={onKeyDown}
      />
      {open && (loading || results.length > 0) && (
        <ul
          id={listId}
          role="listbox"
          className="absolute z-20 mt-1 max-h-56 w-full overflow-auto rounded-lg border border-white/10 bg-zinc-900 py-1 shadow-lg"
        >
          {loading && results.length === 0 && (
            <li className="px-3 py-2 text-xs text-zinc-500">Searching…</li>
          )}
          {results.map((item, i) => (
            <li
              key={`${item.symbol}-${i}`}
              role="option"
              aria-selected={i === highlight}
              className={`cursor-pointer px-3 py-2 text-sm ${
                i === highlight ? "bg-white/10" : "hover:bg-white/5"
              }`}
              onMouseEnter={() => setHighlight(i)}
              onMouseDown={(e) => {
                e.preventDefault();
                select(item);
              }}
            >
              <div className="font-mono font-medium text-zinc-50">{item.symbol}</div>
              {(item.short_name || item.exchange || item.quote_type) && (
                <div className="text-xs text-zinc-500">
                  {[item.short_name, item.exchange, item.quote_type].filter(Boolean).join(" · ")}
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
