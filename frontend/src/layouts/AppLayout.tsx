import type { PropsWithChildren, ReactNode } from "react";
import { AppHeader, AppSidebar } from "../components/layout";
import "../features/dashboard/styles/dashboard-shell.css";

interface AppLayoutProps extends PropsWithChildren {
  headerAction?: {
    label: string;
    onClick: () => void;
    icon?: ReactNode;
  };
}

export default function AppLayout({ children, headerAction }: AppLayoutProps) {
  return (
    <div className="app-shell">
      <AppSidebar />
      <div className="app-shell__main">
        <AppHeader primaryAction={headerAction} />
        <main className="app-shell__content">{children}</main>
      </div>
    </div>
  );
}
