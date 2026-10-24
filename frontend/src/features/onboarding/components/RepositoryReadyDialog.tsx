import { Check, GitBranch, LayoutDashboard, ExternalLink } from "lucide-react";
import { useEffect, useRef } from "react";
import "../styles/dialog.css";

interface RepositoryReadyDialogProps {
  open: boolean;
  repositoryName: string;
  branch: string;
  onDashboard: () => void;
  onRepository: () => void;
}

export function RepositoryReadyDialog({
  open,
  repositoryName,
  branch,
  onDashboard,
  onRepository,
}: RepositoryReadyDialogProps) {
  const cardRef = useRef<HTMLElement>(null);
  const primaryRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    primaryRef.current?.focus();
  }, [open]);

  if (!open) return null;

  return (
    <div className="devpilot-dialog-overlay" role="presentation">
      <section
        ref={cardRef}
        className="devpilot-dialog-card devpilot-dialog-card--success"
        role="dialog"
        aria-modal="true"
        aria-labelledby="repository-ready-title"
        aria-describedby="repository-ready-description"
        onKeyDown={(event) => {
          if (event.key === "Escape") {
            event.preventDefault();
            onDashboard();
          } else if (event.key === "Tab") {
            const buttons = cardRef.current?.querySelectorAll<HTMLButtonElement>("button:not(:disabled)");
            if (!buttons?.length) return;
            const first = buttons[0];
            const last = buttons[buttons.length - 1];
            if (event.shiftKey && document.activeElement === first) {
              event.preventDefault();
              last.focus();
            } else if (!event.shiftKey && document.activeElement === last) {
              event.preventDefault();
              first.focus();
            }
          }
        }}
      >
        <div className="devpilot-dialog-icon devpilot-dialog-icon--success">
          <Check size={24} aria-hidden="true" />
        </div>
        <h2 id="repository-ready-title">Repository is ready</h2>
        <p id="repository-ready-description">
          DevPilot confirmed and saved this repository configuration.
        </p>
        <dl className="repository-ready-summary">
          <div><dt>Repository</dt><dd>{repositoryName}</dd></div>
          <div><dt><GitBranch size={14} /> Default branch</dt><dd>{branch}</dd></div>
        </dl>
        <div className="devpilot-dialog-actions">
          <button type="button" className="devpilot-dialog-button devpilot-dialog-button--ghost" onClick={onRepository}>
            View Repository <ExternalLink size={14} />
          </button>
          <button ref={primaryRef} type="button" className="devpilot-dialog-button devpilot-dialog-button--primary" onClick={onDashboard}>
            Go to Dashboard <LayoutDashboard size={14} />
          </button>
        </div>
      </section>
    </div>
  );
}
