import type { PropsWithChildren, ReactNode } from "react";
import { useEffect } from "react";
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

  // The header and sidebar show who is signed in; load that once for
  // the whole shell instead of hardcoding a name.
  useEffect(() => {
    void ensureProfile();
  }, [ensureProfile]);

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
