import { NavLink } from "react-router-dom";
import {
  BarChart3,
  Bell,
  Bot,
  FileSearch,
  FolderOpen,
  Grid2X2,
  Settings,
} from "lucide-react";
import { FaGithub } from "react-icons/fa";
import logoSrc from "../assets/devpilot-logo.png";
import { useProfileStore } from "../features/auth/store/profileStore";

// This is DevPilot's one global shell, shared by every screen behind
// login — Dashboard, Issues, Issue Details, AI Analysis, Engineering
// Plan, all of it. Per the Week 3 design review: only the content
// area is allowed to change between screens; the sidebar/header
// structure, labels, and proportions stay fixed so every screen reads
// as one application, not a set of individually redesigned pages.
const navigation = [
  { label: "Dashboard", to: "/dashboard", icon: Grid2X2 },
  { label: "Repositories", to: "/repositories", icon: FolderOpen },
  { label: "Issues", to: "/issues", icon: FileSearch },
  { label: "AI Workflow", to: "/engineering-plan", icon: Bot },
  { label: "Reports", to: "/reports", icon: BarChart3 },
  { label: "Notifications", to: "/notifications", icon: Bell },
  { label: "Settings", to: "/settings", icon: Settings },
];

export function AppSidebar({ mobileOpen = false, onNavigate }: { mobileOpen?: boolean; onNavigate?: () => void }) {
  const username = useProfileStore((state) => state.profile?.username);

  return (
    <aside className={`app-sidebar${mobileOpen ? " is-mobile-open" : ""}`} id="app-navigation" aria-label="Main navigation">
      <div className="app-sidebar__brand">
        <img src={logoSrc} alt="DevPilot" />
      </div>

      <nav className="app-sidebar__nav">
        {navigation.map(({ label, to, icon: Icon }) => (
          <NavLink
            key={label}
            to={to}
            className={({ isActive }) =>
              `app-sidebar__link${isActive ? " is-active" : ""}`
            }
            aria-label={label}
            onClick={onNavigate}
          >
            <Icon size={21} strokeWidth={1.75} aria-hidden="true" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="app-sidebar__github">
        <FaGithub size={20} aria-hidden="true" />
        <div>
          <strong>Signed in with GitHub</strong>
          <span>{username ?? "…"}</span>
        </div>
        <i aria-hidden="true" />
      </div>
    </aside>
  );
}
