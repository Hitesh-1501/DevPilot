import { Link, useLocation } from "react-router-dom";
import { BarChart3, Bell, BookOpenCheck, CircleAlert, FolderOpen, House, MoreVertical, Settings, Workflow } from "lucide-react";
import logoSrc from "../assets/devpilot-logo.png";
import { useProfileStore } from "../features/auth/store/profileStore";

const navigation = [
  { label: "Dashboard", to: "/dashboard", icon: House },
  { label: "Repositories", to: "/repositories", icon: FolderOpen },
  { label: "Issues", to: "/issues", icon: CircleAlert },
  { label: "AI Workflow", to: "/engineering-plan", icon: Workflow },
  { label: "Reports", to: "/reports", icon: BarChart3 },
  { label: "Knowledge Base", to: "/knowledge", icon: BookOpenCheck },
  { label: "Notifications", to: "/notifications", icon: Bell },
  { label: "Settings", to: "/settings", icon: Settings },
];

function activeNavigation(path: string) {
  if (path.startsWith("/repositories")) return "/repositories";
  if (path === "/engineering-plan" || /\/(workflow|engineering-plan)$/.test(path)) return "/engineering-plan";
  if (path.startsWith("/issues")) return "/issues";
  if (path === "/profile") return "/settings";
  return navigation.find(({ to }) => path === to)?.to ?? "";
}

export function AppSidebar({ mobileOpen = false, onNavigate }: { mobileOpen?: boolean; onNavigate?: () => void }) {
  const location = useLocation();
  const profile = useProfileStore((state) => state.profile);
  const current = activeNavigation(location.pathname);
  const workflowContext = /^\/issues\/([^/]+)\/(\d+)\/(workflow|engineering-plan)$/.exec(location.pathname);
  const workflowTarget = workflowContext
    ? `/issues/${workflowContext[1]}/${workflowContext[2]}/workflow${workflowContext[3] === "workflow" ? location.search : "?view=overview"}`
    : "/engineering-plan";

  return (
    <aside className={`app-sidebar${mobileOpen ? " is-mobile-open" : ""}`} id="app-navigation" aria-label="Main navigation">
      <div className="app-sidebar__brand">
        <img src={logoSrc} alt="DevPilot" />
        <span>AI Engineering Execution Platform</span>
      </div>

      <nav className="app-sidebar__nav" aria-label="Workspace">
        {navigation.map(({ label, to, icon: Icon }) => (
          <Link key={to} to={to === "/engineering-plan" ? workflowTarget : to} className={`app-sidebar__link${current === to ? " is-active" : ""}`} aria-current={current === to ? "page" : undefined} title={label} onClick={onNavigate}>
            <span className="app-sidebar__link-icon"><Icon size={19} strokeWidth={1.8} aria-hidden="true" /></span>
            <span className="app-sidebar__link-label">{label}</span>
          </Link>
        ))}
      </nav>

      <Link className="app-sidebar__account" to="/profile" onClick={onNavigate} title="View profile">
        {profile?.avatar_url ? <img src={profile.avatar_url} alt="" /> : <span className="app-sidebar__account-fallback">{(profile?.username?.[0] ?? "?").toUpperCase()}</span>}
        <span className="app-sidebar__account-copy"><strong>{profile?.name || profile?.username || "Account"}</strong><small>{profile?.email || "View profile"}</small></span>
        <MoreVertical className="app-sidebar__account-more" size={18} aria-hidden="true" />
      </Link>
    </aside>
  );
}
