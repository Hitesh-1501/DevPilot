import { Bell, ChevronDown, Search } from "lucide-react";

export function AppHeader() {
  return (
    <header className="app-header">
      <div className="app-header__search">
        <Search size={20} aria-hidden="true" />
        <input aria-label="Search repositories" placeholder="Search repositories..." />
        <kbd>⌘K</kbd>
      </div>

      <div className="app-header__actions">
        <button type="button" className="app-header__icon" aria-label="Notifications">
          <Bell size={22} aria-hidden="true" />
          <span aria-hidden="true">1</span>
        </button>
        <button type="button" className="app-header__profile" aria-label="Open profile menu">
          <span className="app-header__avatar">H</span>
          <strong>Hitesh</strong>
          <ChevronDown size={17} aria-hidden="true" />
        </button>
      </div>
    </header>
  );
}
