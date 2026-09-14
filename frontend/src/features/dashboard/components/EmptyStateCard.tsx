import type { LucideIcon } from "lucide-react";

interface EmptyStateCardProps {
  title: string;
  description: string;
  button: string;
  icon: LucideIcon;
  tone: "purple" | "blue" | "green";
  onButtonClick?: () => void;
}

export function EmptyStateCard({ title, description, button, icon: Icon, tone, onButtonClick }: EmptyStateCardProps) {
  return (
    <article className="dashboard-empty-card">
      <Icon className={`dashboard-empty-card__icon dashboard-empty-card__icon--${tone}`} size={52} strokeWidth={1.35} aria-hidden="true" />
      <div>
        <h3>{title}</h3>
        <p>{description}</p>
        <button type="button" className={`dashboard-empty-card__button dashboard-empty-card__button--${tone}`} onClick={onButtonClick}>{button}</button>
      </div>
    </article>
  );
}
