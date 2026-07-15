import type { RiskScore } from "../lib/types";
import { Badge } from "./ui/Badge";

const TONE: Record<string, "danger" | "warn" | "gold" | "ok" | "neutral"> = {
  CRITICAL: "danger",
  HIGH: "warn",
  MID: "gold",
  LOW: "ok",
};

export function TierBadge({
  tier,
  score,
}: {
  tier: RiskScore["tier"] | null | undefined;
  score?: number;
}) {
  const tone = tier ? TONE[tier] : "neutral";
  return (
    <Badge tone={tone} soft className="gap-1">
      {tier ?? "—"}
      {score !== undefined && score !== null && (
        <span className="opacity-70 font-mono">· {score.toFixed(0)}</span>
      )}
    </Badge>
  );
}
