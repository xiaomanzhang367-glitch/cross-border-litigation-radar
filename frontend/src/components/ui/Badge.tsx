import type { HTMLAttributes } from "react";
import { cn } from "../../lib/cn";

type Tone = "neutral" | "brand" | "gold" | "danger" | "warn" | "ok";

interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  tone?: Tone;
  soft?: boolean;
}

const solid: Record<Tone, string> = {
  neutral: "bg-ink-800 text-white",
  brand: "bg-ink-800 text-white",
  gold: "bg-gold-400 text-ink-900",
  danger: "bg-danger text-white",
  warn: "bg-warn text-white",
  ok: "bg-ok text-white",
};

const softTone: Record<Tone, string> = {
  neutral: "bg-ink-100 text-ink-700 border-ink-200",
  brand: "bg-ink-50 text-ink-700 border-ink-200",
  gold: "bg-gold-50 text-gold-700 border-gold-200",
  danger: "bg-danger-soft text-danger border-red-200",
  warn: "bg-warn-soft text-warn border-amber-200",
  ok: "bg-ok-soft text-ok border-emerald-200",
};

export function Badge({ tone = "neutral", soft, className, ...rest }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium border",
        soft ? softTone[tone] : `${solid[tone]} border-transparent`,
        className
      )}
      {...rest}
    />
  );
}
