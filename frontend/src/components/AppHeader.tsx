import type { ReactNode } from "react";
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bell, ChevronDown, LogOut, Search, UserRound } from "lucide-react";
import { useProfileStore } from "../features/auth/store/profileStore";
import { signOut } from "../features/auth/utils/signOut";

interface AppHeaderProps {
  /** Optional page-specific primary action shown before the bell/profile,
   * e.g. "+ Analyze Issue" on the issues screens. Omitted elsewhere. */
  primaryAction?: {
    label: string;
    onClick: () => void;
    icon?: ReactNode;
  };
}

export function AppHeader({ primaryAction }: AppHeaderProps) {
  const navigate = useNavigate();
  const username = useProfileStore((state) => state.profile?.username);

  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!menuOpen) return;

    const handleClickOutside = (event: MouseEvent) => {
      if (!menuRef.current?.contains(event.target as Node)) {
        setMenuOpen(false);
      }
    };

    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, [menuOpen]);

  const handleLogout = () => {
    setMenuOpen(false);

    // Revokes the session, clears per-user client state, and signs out.
    signOut();

    // A deliberate logout returns to the landing page (not the login
    // screen). ProtectedRoute does the same for the signed-out state;
    // navigating here as well keeps it explicit.
    navigate("/", { replace: true });
  };

  return (
    <header className="app-header">
      <div className="app-header__search">
        <Search size={20} aria-hidden="true" />
        <input aria-label="Search repositories" placeholder="Search repositories..." />
        <kbd>⌘K</kbd>
      </div>

      <div className="app-header__actions">
        {primaryAction && (
          <button
            type="button"
            className="app-header__primary-action"
            onClick={primaryAction.onClick}
          >
            {primaryAction.icon}
            <span>{primaryAction.label}</span>
            <ChevronDown size={15} aria-hidden="true" />
          </button>
        )}

        <button
          type="button"
          className="app-header__icon"
          aria-label="Notifications"
          onClick={() => navigate("/notifications")}
        >
          <Bell size={22} aria-hidden="true" />
          <span aria-hidden="true">1</span>
        </button>

        <div className="app-header__profile" ref={menuRef}>
          <button
            type="button"
            className="app-header__profile-trigger"
            onClick={() => setMenuOpen((open) => !open)}
            aria-haspopup="menu"
            aria-expanded={menuOpen}
          >
            <span className="app-header__avatar">
              {(username?.[0] ?? "?").toUpperCase()}
            </span>
            <strong>{username ?? "Account"}</strong>
            <ChevronDown size={17} aria-hidden="true" />
          </button>

          {menuOpen && (
            <div className="app-header__profile-menu" role="menu">
              <button
                type="button"
                role="menuitem"
                onClick={() => {
                  setMenuOpen(false);
                  navigate("/settings");
                }}
              >
                <UserRound size={16} aria-hidden="true" />
                View Profile
              </button>
              <button
                type="button"
                role="menuitem"
                className="app-header__profile-menu-logout"
                onClick={handleLogout}
              >
                <LogOut size={16} aria-hidden="true" />
                Log Out
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
