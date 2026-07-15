import { forwardRef, type ButtonHTMLAttributes } from "react";
import { cn } from "../../lib/cn";

type Variant = "primary" | "secondary" | "ghost" | "danger" | "gold";
type Size = "sm" | "md" | "lg";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
}

const V: Record<Variant, string> = {
  primary:
    "bg-ink-800 text-white hover:bg-ink-900 focus-visible:ring-ink-800 shadow-sm",
  secondary:
    "bg-white text-ink-800 border border-ink-200 hover:border-ink-400 hover:bg-ink-50",
  ghost: "text-ink-700 hover:bg-ink-50",
  danger:
    "bg-danger text-white hover:bg-red-700 focus-visible:ring-red-500 shadow-sm",
  gold:
    "bg-gold-400 text-ink-900 hover:bg-gold-500 focus-visible:ring-gold-400 shadow-sm",
};

const S: Record<Size, string> = {
  sm: "h-8 px-3 text-xs",
  md: "h-10 px-4 text-sm",
  lg: "h-12 px-6 text-base",
};

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { className, variant = "primary", size = "md", ...rest },
  ref
) {
  return (
    <button
      ref={ref}
      className={cn(
        "inline-flex items-center justify-center gap-1.5 rounded-md font-medium transition disabled:opacity-50 disabled:cursor-not-allowed whitespace-nowrap",
        V[variant],
        S[size],
        className
      )}
      {...rest}
    />
  );
});
