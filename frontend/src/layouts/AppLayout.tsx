import type { PropsWithChildren, ReactNode } from "react";
import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { AppHeader, AppSidebar } from "../components/layout";
import { useProfileStore } from "../features/auth/store/profileStore";
import "../features/dashboard/styles/dashboard-shell.css";

interface AppLayoutProps extends PropsWithChildren {
  headerAction?: {
    label: string;
    onClick: () => void;
    icon?: ReactNode;
  };
}

export default function AppLayout({ children, headerAction }: AppLayoutProps) {
  const ensureProfile = useProfileStore((state) => state.ensureProfile);
  const [navigationOpen, setNavigationOpen] = useState(false);
  const location = useLocation();

  // The header and sidebar show who is signed in; load that once for
  // the whole shell instead of hardcoding a name.
  useEffect(() => {
    void ensureProfile();
  }, [ensureProfile]);

  useEffect(() => { setNavigationOpen(false); }, [location.pathname]);
  useEffect(() => {
    if (!navigationOpen) return;
    const firstLink = document.querySelector<HTMLAnchorElement>(".app-sidebar.is-mobile-open .app-sidebar__link");
    firstLink?.focus();
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setNavigationOpen(false);
        document.querySelector<HTMLButtonElement>(".app-header__menu")?.focus();
      }
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [navigationOpen]);

  return (
    <div className="app-shell">
      <a className="app-skip-link" href="#main-content">Skip to content</a>
      <AppSidebar mobileOpen={navigationOpen} onNavigate={() => setNavigationOpen(false)} />
      {navigationOpen && <button type="button" className="app-shell__scrim" aria-label="Close navigation" onClick={() => setNavigationOpen(false)} />}
      <div className="app-shell__main">
        <AppHeader primaryAction={headerAction} navigationOpen={navigationOpen} onToggleNavigation={() => setNavigationOpen((open) => !open)} />
        <main className="app-shell__content" id="main-content" tabIndex={-1}>{children}</main>
      </div>
    </div>
  );
}
