import type { RiskScore } from "./types";

export function tierColor(tier: RiskScore["tier"] | null | undefined): string {
  switch (tier) {
    case "CRITICAL":
      return "bg-red-100 text-red-700 border-red-300";
    case "HIGH":
      return "bg-orange-100 text-orange-700 border-orange-300";
    case "MID":
      return "bg-amber-100 text-amber-700 border-amber-300";
    case "LOW":
      return "bg-emerald-100 text-emerald-700 border-emerald-300";
    default:
      return "bg-slate-100 text-slate-600 border-slate-300";
  }
}

export function tierLabel(tier: RiskScore["tier"] | null | undefined): string {
  return tier ?? "—";
}

export function daysUntil(dateStr: string | null): number | null {
  if (!dateStr) return null;
  const target = new Date(dateStr);
  const now = new Date();
  return Math.round((target.getTime() - now.getTime()) / 86400000);
}

export function formatDate(dateStr: string | null): string {
  if (!dateStr) return "—";
  const d = new Date(dateStr);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}
