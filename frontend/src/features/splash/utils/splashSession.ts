// The splash screen is a "welcome to the site" moment, not something to
// replay on every navigation. Everything that leaves the SPA - the
// round-trip to GitHub's OAuth screen, an expired-session redirect to
// /login, a manual refresh - reloads the page and remounts <App />,
// which used to reset the splash state and show it again each time.
//
// sessionStorage survives those reloads but is cleared when the tab is
// closed, so the splash shows once per visit to the site: the first
// time it's opened, and again only in a fresh tab/browser session.
const SPLASH_SEEN_KEY = "devpilot-splash-seen";

export function hasSeenSplash(): boolean {
  try {
    return window.sessionStorage.getItem(SPLASH_SEEN_KEY) === "1";
  } catch {
    // Storage can be unavailable (private mode, blocked cookies). Fall
    // back to showing the splash rather than failing to render.
    return false;
  }
}

export function markSplashSeen(): void {
  try {
    window.sessionStorage.setItem(SPLASH_SEEN_KEY, "1");
  } catch {
    // Ignore - worst case the splash shows again on the next reload.
  }
}
