import type { PropsWithChildren } from "react";
import { AppHeader, AppSidebar } from "../components/layout";
import "../features/dashboard/styles/dashboard-shell.css";

export default function AppLayout({ children }: PropsWithChildren) {
  return (
    <div className="app-shell">
      <AppSidebar />
      <div className="app-shell__main">
        <AppHeader />
        <main className="app-shell__content">{children}</main>
      </div>
    </div>
  );
}
