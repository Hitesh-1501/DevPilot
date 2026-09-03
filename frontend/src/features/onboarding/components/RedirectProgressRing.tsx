interface RedirectProgressRingProps {
  progress: number;
  secondsLeft: number;
}

export function RedirectProgressRing({
  progress,
  secondsLeft,
}: RedirectProgressRingProps) {
  const size = 46;
  const stroke = 4;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.min(100, Math.max(0, progress));
  const offset = circumference - (clamped / 100) * circumference;

  return (
    <div className="redirect-ring" role="status" aria-live="polite">
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="#232f42"
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="url(#redirect-ring-gradient)"
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
        />
        <defs>
          <linearGradient id="redirect-ring-gradient" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#7133f2" />
            <stop offset="100%" stopColor="#4fc9ec" />
          </linearGradient>
        </defs>
      </svg>
      <span className="redirect-ring__count">{secondsLeft}</span>
    </div>
  );
}
