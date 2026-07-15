import { tierColor, tierLabel } from "../lib/utils";
import type { RiskScore } from "../lib/types";

export function TierBadge({ tier, score }: { tier: RiskScore["tier"] | null | undefined; score?: number }) {
  return (
    <span
      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium border ${tierColor(tier)}`}
    >
      {tierLabel(tier)}
      {score !== undefined && score !== null && (
        <span className="opacity-70">· {score.toFixed(0)}</span>
      )}
    </span>
  );
}
