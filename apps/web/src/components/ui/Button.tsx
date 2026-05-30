import type { ButtonHTMLAttributes, ReactNode } from "react";

type Variant = "primary" | "secondary" | "ghost" | "danger";

type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: Variant;
  children: ReactNode;
  className?: string;
};

const variants: Record<Variant, string> = {
  primary:
    "bg-zinc-50 text-zinc-950 hover:bg-white disabled:bg-zinc-600 disabled:text-zinc-400",
  secondary:
    "border border-white/15 bg-transparent text-zinc-50 hover:bg-white/5 disabled:opacity-50",
  ghost: "bg-transparent text-zinc-400 hover:text-zinc-50 disabled:opacity-50",
  danger:
    "bg-transparent text-zinc-500 hover:text-red-400 disabled:opacity-30 disabled:hover:text-zinc-500",
};

const base =
  "inline-flex items-center justify-center gap-2 rounded-lg px-4 py-2.5 text-sm font-medium transition-colors";

export function buttonClassName(variant: Variant = "primary", className = ""): string {
  return `${base} ${variants[variant]} ${className}`;
}

export function Button({
  variant = "primary",
  className = "",
  children,
  type = "button",
  ...props
}: Props) {
  return (
    <button
      type={type}
      className={buttonClassName(variant, className)}
      {...props}
    >
      {children}
    </button>
  );
}
