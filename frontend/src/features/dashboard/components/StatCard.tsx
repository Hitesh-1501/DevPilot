import type { LucideIcon } from "lucide-react";

interface StatCardProps {
  title: string;
  value: string;
  caption: string;
  icon: LucideIcon;
  tone: "purple" | "blue" | "green" | "amber";
}

export function StatCard({ title, value, caption, icon: Icon, tone }: StatCardProps) {
  return (
    <article className="dashboard-stat-card">
      <div className={`dashboard-icon dashboard-icon--${tone}`}>
        <Icon size={25} strokeWidth={1.8} aria-hidden="true" />
      </div>
      <div className="dashboard-stat-card__body">
        <span>{title}</span>
        <strong>{value}</strong>
        <small>{caption}</small>
      </div>
    </article>
  );
}
