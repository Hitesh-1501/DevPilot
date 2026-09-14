import { ChevronRight } from "lucide-react";
import type { LucideIcon } from "lucide-react";

interface QuickActionProps {
  title: string;
  description: string;
  icon: LucideIcon;
  tone: "purple" | "blue" | "green";
  onClick?: () => void;
}

export function QuickAction({ title, description, icon: Icon, tone, onClick }: QuickActionProps) {
  return (
    <button type="button" className="dashboard-quick-action" onClick={onClick}>
      <span className={`dashboard-quick-action__icon dashboard-quick-action__icon--${tone}`}>
        <Icon size={24} strokeWidth={1.8} aria-hidden="true" />
      </span>
      <span className="dashboard-quick-action__copy">
        <strong>{title}</strong>
        <small>{description}</small>
      </span>
      <ChevronRight size={20} aria-hidden="true" />
    </button>
  );
}
