import type { Metadata } from "next";
import Link from "next/link";
import { ClerkProvider } from "@clerk/nextjs";
import { Inter, IBM_Plex_Mono } from "next/font/google";
import "./globals.css";
import { Providers } from "@/components/auth/Providers";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
});

const mono = IBM_Plex_Mono({
  weight: ["400", "500"],
  subsets: ["latin"],
  variable: "--font-mono",
});

export const metadata: Metadata = {
  title: "Portfolio Analyzer",
  description: "Institutional-grade portfolio risk analysis",
};

const navLink =
  "text-sm text-zinc-400 transition-colors hover:text-zinc-50";

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const publishableKey = process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY;
  const body = (
    <html lang="en" className={`${inter.variable} ${mono.variable}`}>
      <body className="min-h-screen font-sans">
        <header className="sticky top-0 z-50 border-b border-white/10 bg-canvas/80 px-6 py-4 backdrop-blur-md">
          <div className="mx-auto flex max-w-6xl items-center justify-between">
            <Link href="/" className="text-lg font-semibold tracking-tight text-zinc-50">
              Portfolio Analyzer
            </Link>
            <nav className="flex gap-6">
              <Link href="/dashboard" className={navLink}>
                Dashboard
              </Link>
              <Link href="/portfolios" className={navLink}>
                History
              </Link>
              <Link href="/pricing" className={navLink}>
                Pricing
              </Link>
              <Link href="/account" className={navLink}>
                Account
              </Link>
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-6xl px-6 py-8">
          <Providers>{children}</Providers>
        </main>
      </body>
    </html>
  );

  if (publishableKey) {
    return <ClerkProvider publishableKey={publishableKey}>{body}</ClerkProvider>;
  }
  return body;
}
