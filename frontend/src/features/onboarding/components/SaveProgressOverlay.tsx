import { Loader2 } from "lucide-react";
import "../styles/save-progress.css";

interface SaveProgressOverlayProps {
  open: boolean;
  progress: number;
  label: string;
}

export function SaveProgressOverlay({
  open,
  progress,
  label,
}: SaveProgressOverlayProps) {
  if (!open) return null;

  const clamped = Math.min(100, Math.max(0, Math.round(progress)));

  return (
    <div className="devpilot-save-overlay" role="status" aria-live="polite">
      <div className="devpilot-save-overlay__card">
        <Loader2
          size={30}
          className="devpilot-save-overlay__spinner"
          aria-hidden="true"
        />

        <h2>Saving your configuration</h2>
        <p>{label}</p>

        <div
          className="devpilot-save-overlay__bar"
          role="progressbar"
          aria-valuenow={clamped}
          aria-valuemin={0}
          aria-valuemax={100}
        >
          <div
            className="devpilot-save-overlay__bar-fill"
            style={{ width: `${clamped}%` }}
          />
        </div>

        <span className="devpilot-save-overlay__percent">{clamped}%</span>
      </div>
    </div>
  );
}
