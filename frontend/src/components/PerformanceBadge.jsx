const BADGE_MAP = {
  excellent: "badge excellent",
  good: "badge good",
  critical: "badge critical"
};

export default function PerformanceBadge({ value, invert = false }) {
  let status = "critical";
  if ((!invert && value >= 80) || (invert && value <= 20)) {
    status = "excellent";
  } else if ((!invert && value >= 60) || (invert && value <= 40)) {
    status = "good";
  }

  return <span className={BADGE_MAP[status]}>{status[0].toUpperCase() + status.slice(1)}</span>;
}
