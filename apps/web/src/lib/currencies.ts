/** Supported holding currencies (ISO 4217). Values stored on holdings are converted to USD in analysis. */
export const SUPPORTED_CURRENCIES = [
  { code: "USD", label: "USD — US Dollar" },
  { code: "IDR", label: "IDR — Indonesian Rupiah" },
  { code: "EUR", label: "EUR — Euro" },
  { code: "GBP", label: "GBP — British Pound" },
  { code: "JPY", label: "JPY — Japanese Yen" },
  { code: "SGD", label: "SGD — Singapore Dollar" },
  { code: "AUD", label: "AUD — Australian Dollar" },
  { code: "CAD", label: "CAD — Canadian Dollar" },
  { code: "CHF", label: "CHF — Swiss Franc" },
  { code: "HKD", label: "HKD — Hong Kong Dollar" },
  { code: "CNY", label: "CNY — Chinese Yuan" },
  { code: "KRW", label: "KRW — South Korean Won" },
  { code: "INR", label: "INR — Indian Rupee" },
  { code: "THB", label: "THB — Thai Baht" },
  { code: "MYR", label: "MYR — Malaysian Ringgit" },
] as const;

export type CurrencyCode = (typeof SUPPORTED_CURRENCIES)[number]["code"];

export function defaultCurrencyForTicker(ticker: string): CurrencyCode {
  const t = ticker.trim().toUpperCase();
  if (t.endsWith(".JK")) return "IDR";
  if (t.endsWith("-USD") || t.includes("USD")) return "USD";
  return "USD";
}

export function normalizeCurrency(code: string): CurrencyCode {
  const upper = code.trim().toUpperCase();
  const found = SUPPORTED_CURRENCIES.find((c) => c.code === upper);
  return found?.code ?? "USD";
}
