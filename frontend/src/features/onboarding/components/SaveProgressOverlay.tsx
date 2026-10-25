import { Loader2 } from "lucide-react";
import "../styles/save-progress.css";

interface SaveProgressOverlayProps {
  open: boolean;
  label: string;
}

export function SaveProgressOverlay({
  open,
  label,
}: SaveProgressOverlayProps) {
  if (!open) return null;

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
          aria-label="Configuration save in progress"
        >
          <div className="devpilot-save-overlay__bar-fill" />
        </div>
      </div>
    </div>
  );
}
