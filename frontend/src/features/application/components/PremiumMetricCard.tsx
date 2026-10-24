import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

export type PremiumMetricTone = "blue" | "violet" | "red" | "green" | "amber";

const WAVE_PATHS: Record<PremiumMetricTone, string> = {
  blue: "M1 25 C12 23 15 13 26 17 S41 30 53 17 S69 8 83 12 S101 22 119 5",
  violet: "M1 21 C12 19 19 28 31 19 S48 6 61 13 S76 27 88 16 S105 8 119 11",
  red: "M1 9 C15 6 17 22 31 21 S49 8 61 13 S77 30 90 18 S103 7 119 22",
  green: "M1 27 C14 25 18 17 30 20 S46 26 58 15 S75 13 86 9 S103 15 119 4",
  amber: "M1 24 C11 21 17 9 29 14 S44 29 58 19 S73 7 87 14 S104 24 119 9",
};

export function PremiumMetricCard({
  icon: Icon,
  label,
  value,
  helper,
  tone,
  className = "",
}: {
  icon: LucideIcon;
  label: string;
  value: ReactNode;
  helper: ReactNode;
  tone: PremiumMetricTone;
  className?: string;
}) {
  return <article className={`premium-metric-card is-${tone} ${className}`.trim()}>
    <span className="premium-metric-card__icon" aria-hidden="true"><Icon size={19} /></span>
    <div className="premium-metric-card__copy">
      <small>{label}</small>
      <strong>{value}</strong>
      <span>{helper}</span>
    </div>
    <svg className="premium-metric-card__wave" viewBox="0 0 120 32" aria-hidden="true"><path d={WAVE_PATHS[tone]} /></svg>
  </article>;
}
