import { useState } from "react";
import { Menu, X } from "lucide-react";
import { navItems } from "../data/landing.data";
import logoSrc from "../../../assets/devpilot-logo.png";

export function LandingNavbar() {
  const [menuOpen, setMenuOpen] = useState(false);

  const closeMenu = () => setMenuOpen(false);

  return (
    <header className="landing-navbar">
      <div className="landing-container landing-navbar__inner">
        <a className="landing-brand" href="#home" aria-label="DevPilot home" onClick={closeMenu}>
          <img src={logoSrc} alt="DevPilot" className="landing-brand__logo" />
        </a>

        <nav className="landing-nav" aria-label="Primary navigation">
          {navItems.map((item, index) => (
            <a
              key={item.href}
              href={item.href}
              className={`landing-nav__link ${index === 0 ? "is-active" : ""}`}
            >
              {item.label}
            </a>
          ))}
        </nav>

        <div className="landing-navbar__actions">
          <a className="landing-button landing-button--outline landing-button--small" href="/login">
            Login
          </a>
          <a className="landing-button landing-button--gradient landing-button--small" href="/login">
            Get Started
          </a>
        </div>

        <button
          type="button"
          className="landing-menu-button"
          aria-label={menuOpen ? "Close navigation menu" : "Open navigation menu"}
          aria-expanded={menuOpen}
          onClick={() => setMenuOpen((value) => !value)}
        >
          {menuOpen ? <X size={22} /> : <Menu size={22} />}
        </button>
      </div>

      {menuOpen && (
        <div className="landing-mobile-nav">
          <div className="landing-container landing-mobile-nav__inner">
            {navItems.map((item) => (
              <a key={item.href} href={item.href} onClick={closeMenu}>
                {item.label}
              </a>
            ))}
            <a href="/login" onClick={closeMenu}>Login</a>
            <a href="/login" className="landing-mobile-nav__cta" onClick={closeMenu}>
              Get Started
            </a>
          </div>
        </div>
      )}
    </header>
  );
}
