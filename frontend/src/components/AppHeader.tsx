import type { ReactNode } from "react";
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bell, ChevronDown, LogOut, Menu, Search, Settings, UserRound } from "lucide-react";
import { useProfileStore } from "../features/auth/store/profileStore";
import { signOut } from "../features/auth/utils/signOut";
import { getNotifications } from "../features/application/api/applicationApi";

interface AppHeaderProps {
  onToggleNavigation?: () => void;
  navigationOpen?: boolean;
  /** Optional page-specific primary action shown before the bell/profile,
   * e.g. "+ Analyze Issue" on the issues screens. Omitted elsewhere. */
  primaryAction?: {
    label: string;
    onClick: () => void;
    icon?: ReactNode;
  };
}

export function AppHeader({ primaryAction, onToggleNavigation, navigationOpen = false }: AppHeaderProps) {
  const navigate = useNavigate();
  const profile = useProfileStore((state) => state.profile);
  const username = profile?.username;
  const avatarUrl = profile?.avatar_url;

  const [menuOpen, setMenuOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [search, setSearch] = useState("");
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

  useEffect(() => {
    let active = true;
    const refresh = () => { void getNotifications({ per_page: 1 }).then((data) => { if (active) setUnreadCount(data.unread_count); }).catch(() => undefined); };
    refresh();
    window.addEventListener("devpilot:notifications-changed", refresh);
    return () => { active = false; window.removeEventListener("devpilot:notifications-changed", refresh); };
  }, []);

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
      <button type="button" className="app-header__menu" aria-label={navigationOpen ? "Close navigation" : "Open navigation"} aria-controls="app-navigation" aria-expanded={navigationOpen} onClick={onToggleNavigation}>
        <Menu size={20} aria-hidden="true" />
      </button>
      <form className="app-header__search" role="search" onSubmit={(event) => { event.preventDefault(); navigate(search.trim() ? `/repositories?search=${encodeURIComponent(search.trim())}` : "/repositories"); }}>
        <Search size={18} aria-hidden="true" />
        <input aria-label="Search repositories" placeholder="Search repositories" value={search} onChange={(event) => setSearch(event.target.value)} />
        <button type="submit" aria-label="Submit repository search">Search</button>
      </form>

      <div className="app-header__actions">
        {primaryAction && (
          <button
            type="button"
            className="app-header__primary-action"
            aria-label={primaryAction.label}
            onClick={primaryAction.onClick}
          >
            {primaryAction.icon}
            <span>{primaryAction.label}</span>
          </button>
        )}

        <button
          type="button"
          className="app-header__icon"
          aria-label="Notifications"
          onClick={() => navigate("/notifications")}
        >
          <Bell size={22} aria-hidden="true" />
          {unreadCount > 0 && <span aria-label={`${unreadCount} unread notifications`}>{unreadCount > 99 ? "99+" : unreadCount}</span>}
        </button>

        <button type="button" className="app-header__icon app-header__settings" aria-label="Settings" onClick={() => navigate("/settings")}>
          <Settings size={20} aria-hidden="true" />
        </button>

        <div className="app-header__profile" ref={menuRef}>
          <button
            type="button"
            className="app-header__profile-trigger"
            onClick={() => setMenuOpen((open) => !open)}
            aria-haspopup="menu"
            aria-expanded={menuOpen}
          >
            {avatarUrl ? <img className="app-header__avatar app-header__avatar-image" src={avatarUrl} alt="" /> : <span className="app-header__avatar">{(username?.[0] ?? "?").toUpperCase()}</span>}
            <span className="app-header__profile-copy"><strong>{profile?.name || username || "Account"}</strong><small>{profile?.email || "View profile"}</small></span>
            <ChevronDown size={17} aria-hidden="true" />
          </button>

          {menuOpen && (
            <div className="app-header__profile-menu" role="menu">
              <button
                type="button"
                role="menuitem"
                onClick={() => {
                  setMenuOpen(false);
                  navigate("/profile");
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
