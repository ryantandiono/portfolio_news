import type { ReactNode } from "react";

type Props = {
  children: ReactNode;
  className?: string;
};

export function SectionLabel({ children, className = "" }: Props) {
  return (
    <p
      className={`text-xs font-medium uppercase tracking-widest text-zinc-500 ${className}`}
    >
      {children}
    </p>
  );
}
