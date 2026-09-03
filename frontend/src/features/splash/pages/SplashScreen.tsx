import logoSrc from "../../../assets/devpilot-logo.png";
import "../styles/splash.css";

interface SplashScreenProps {
  isLeaving?: boolean;
}

export function SplashScreen({ isLeaving = false }: SplashScreenProps) {
  return (
    <main
      className={`devpilot-splash ${isLeaving ? "is-leaving" : ""}`}
      role="status"
      aria-live="polite"
    >
      <div className="devpilot-splash__ambient devpilot-splash__ambient--purple" />
      <div className="devpilot-splash__ambient devpilot-splash__ambient--cyan" />
      <div className="devpilot-splash__stars" aria-hidden="true" />

      <div className="devpilot-splash__content">
        <div className="devpilot-splash__brand">
          <img src={logoSrc} alt="DevPilot" className="devpilot-splash__logo" />
          <span className="devpilot-splash__ai-badge">AI</span>
        </div>

        <p className="devpilot-splash__tagline">
          AI-Powered Development, Automated.
        </p>

        <div className="devpilot-splash__progress">
          <div className="devpilot-splash__progress-fill" />
        </div>

        <p className="devpilot-splash__loading">
          Loading DevPilot AI<span className="devpilot-splash__dots" aria-hidden="true" />
        </p>
      </div>
    </main>
  );
}
