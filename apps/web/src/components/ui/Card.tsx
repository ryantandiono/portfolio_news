import type { ReactNode } from "react";

type Props = {
  children: ReactNode;
  className?: string;
};

export function Card({ children, className = "" }: Props) {
  return (
    <div
      className={`rounded-xl border border-white/10 bg-zinc-900/40 p-5 backdrop-blur-sm ${className}`}
    >
      {children}
    </div>
  );
}
