import type { PropsWithChildren, ReactNode } from "react";
import { useEffect, useRef, useState } from "react";
import { useLocation } from "react-router-dom";
import { AppHeader, AppSidebar } from "../components/layout";
import { useProfileStore } from "../features/auth/store/profileStore";
import "../features/dashboard/styles/dashboard-shell.css";
import { trapTabKey } from "../utils/keyboard";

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
  const navigationOpenerRef = useRef<HTMLElement | null>(null);
  const location = useLocation();

  // The header and sidebar show who is signed in; load that once for
  // the whole shell instead of hardcoding a name.
  useEffect(() => {
    void ensureProfile();
  }, [ensureProfile]);

  useEffect(() => { setNavigationOpen(false); }, [location.pathname]);
  useEffect(() => {
    if (!navigationOpen) return;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const navigation = document.getElementById("app-navigation");
    const firstLink = navigation?.querySelector<HTMLAnchorElement>(".app-sidebar__link");
    firstLink?.focus();
    const handleNavigationKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        setNavigationOpen(false);
      } else if (navigation) {
        trapTabKey(event, navigation);
      }
    };
    window.addEventListener("keydown", handleNavigationKey);
    return () => {
      window.removeEventListener("keydown", handleNavigationKey);
      document.body.style.overflow = previousOverflow;
      if (navigationOpenerRef.current?.isConnected) navigationOpenerRef.current.focus();
    };
  }, [navigationOpen]);

  const toggleNavigation = () => {
    if (!navigationOpen && document.activeElement instanceof HTMLElement) navigationOpenerRef.current = document.activeElement;
    setNavigationOpen((open) => !open);
  };

  return (
    <div className="app-shell">
      <a className="app-skip-link" href="#main-content">Skip to content</a>
      <AppSidebar mobileOpen={navigationOpen} onNavigate={() => setNavigationOpen(false)} />
      {navigationOpen && <button type="button" className="app-shell__scrim" aria-label="Close navigation" onClick={() => setNavigationOpen(false)} />}
      <div className="app-shell__main">
        <AppHeader primaryAction={headerAction} navigationOpen={navigationOpen} onToggleNavigation={toggleNavigation} />
        <main className="app-shell__content" id="main-content" tabIndex={-1}>{children}</main>
      </div>
    </div>
  );
}
