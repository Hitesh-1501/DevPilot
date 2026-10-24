import { useEffect, useRef, type ReactNode } from "react";
import { AlertTriangle } from "lucide-react";
import "../styles/dialog.css";
import { trapTabKey } from "../../../utils/keyboard";

interface ConfirmDialogProps {
  open: boolean;
  title: string;
  message: ReactNode;
  confirmLabel?: string;
  cancelLabel?: string;
  tone?: "default" | "danger";
  onConfirm: () => void;
  onCancel: () => void;
}

export function ConfirmDialog({
  open,
  title,
  message,
  confirmLabel = "Yes",
  cancelLabel = "No",
  tone = "default",
  onConfirm,
  onCancel,
}: ConfirmDialogProps) {
  const cardRef = useRef<HTMLElement>(null);
  const cancelRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    const previousFocus = document.activeElement;
    cancelRef.current?.focus();
    return () => {
      if (previousFocus instanceof HTMLElement && previousFocus.isConnected) previousFocus.focus();
    };
  }, [open]);

  if (!open) return null;

  return (
    <div
      className="devpilot-dialog-overlay"
      role="presentation"
      onClick={onCancel}
    >
      <section
        ref={cardRef}
        className="devpilot-dialog-card"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="devpilot-dialog-title"
        aria-describedby="devpilot-dialog-message"
        onClick={(event) => event.stopPropagation()}
        onKeyDown={(event) => {
          if (event.key === "Escape") {
            event.preventDefault();
            event.stopPropagation();
            onCancel();
          } else if (event.key === "Tab") {
            if (cardRef.current) trapTabKey(event.nativeEvent, cardRef.current);
          }
        }}
      >
        <div
          className={`devpilot-dialog-icon ${
            tone === "danger" ? "devpilot-dialog-icon--danger" : ""
          }`}
        >
          <AlertTriangle size={22} aria-hidden="true" />
        </div>

        <h2 id="devpilot-dialog-title">{title}</h2>
        <p id="devpilot-dialog-message">{message}</p>

        <div className="devpilot-dialog-actions">
          <button
            type="button"
            className="devpilot-dialog-button devpilot-dialog-button--ghost"
            onClick={onCancel}
            ref={cancelRef}
          >
            {cancelLabel}
          </button>

          <button
            type="button"
            className={`devpilot-dialog-button devpilot-dialog-button--primary ${
              tone === "danger" ? "devpilot-dialog-button--danger" : ""
            }`}
            onClick={onConfirm}
          >
            {confirmLabel}
          </button>
        </div>
      </section>
    </div>
  );
}
