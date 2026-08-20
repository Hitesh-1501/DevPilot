import { NavLink } from "react-router-dom";
import {
  BarChart3,
  Bell,
  Bot,
  Boxes,
  FileWarning,
  GitBranch,
  Grid2X2,
  Settings,
  UserRound,
} from "lucide-react";
import { FaGithub } from "react-icons/fa";
import logoSrc from "../../assets/devpilot-logo.png";

const navigation = [
  { label: "Dashboard", to: "/dashboard", icon: Grid2X2 },
  { label: "Repositories", to: "/repositories", icon: Boxes },
  { label: "Issues", to: "/issues", icon: FileWarning },
  { label: "AI Executions", to: "/engineering-plan", icon: GitBranch },
  { label: "Reports", to: "/reports", icon: BarChart3 },
  { label: "Notifications", to: "/notifications", icon: Bell },
  { label: "Settings", to: "/settings", icon: Settings },
];

export function AppSidebar() {
  return (
    <aside className="app-sidebar" aria-label="Main navigation">
      <div className="app-sidebar__brand">
        <img src={logoSrc} alt="DevPilot" />
        <span>AI</span>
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
          >
            <Icon size={21} strokeWidth={1.75} aria-hidden="true" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="app-sidebar__account">
        <div className="app-sidebar__account-avatar">H</div>
        <div className="app-sidebar__account-copy">
          <strong>Hitesh Badgujar</strong>
          <span>hitesh@example.com</span>
        </div>
        <UserRound size={17} aria-hidden="true" />
      </div>

      <div className="app-sidebar__github" aria-label="GitHub connection status">
        <FaGithub size={22} aria-hidden="true" />
        <div>
          <strong>GitHub Connected</strong>
          <span>hitesh-badgujar</span>
        </div>
        <i aria-hidden="true" />
      </div>
    </aside>
  );
}
