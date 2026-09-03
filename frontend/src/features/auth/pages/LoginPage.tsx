import {
  FileText,
  Grid2X2,
  Loader2,
  LockKeyhole,
  Settings,
  ShieldCheck,
} from "lucide-react";
import { useState } from "react";
import { FaGithub } from "react-icons/fa";
import logoSrc from "../../../assets/devpilot-logo.png";
import { getGitHubLoginUrl } from "../api/authApi";
import "../styles/login.css";

const steps = [
  { label: "GitHub Connected", icon: FaGithub, active: true },
  { label: "Repository Selection", icon: FileText },
  { label: "Permissions", icon: ShieldCheck },
  { label: "Configuration", icon: Settings },
  { label: "Dashboard", icon: Grid2X2 },
];

export default function LoginPage() {
  const [isConnecting, setIsConnecting] = useState(false);

  const handleGitHubLogin = () => {
    if (isConnecting) return;

    setIsConnecting(true);

    // A short, deliberate delay so the loading state is visible before
    // the browser leaves for GitHub's OAuth screen.
    window.setTimeout(() => {
      window.location.assign(getGitHubLoginUrl());
    }, 550);
  };

  return (
    <main className="devpilot-login">
      <div className="devpilot-login__ambient devpilot-login__ambient--purple" />
      <div className="devpilot-login__ambient devpilot-login__ambient--cyan" />
      <div className="devpilot-login__stars" aria-hidden="true" />

      <section className="devpilot-login__card" aria-labelledby="login-title">
        <div className="devpilot-login__brand">
          <div className="devpilot-login__brand-row">
            <img src={logoSrc} alt="DevPilot" />
            <span>AI</span>
          </div>
        </div>

        <header className="devpilot-login__header">
          <h1 id="login-title">
            Connect your
            <br />
            GitHub account
          </h1>

          <p>
            Sign in with GitHub to connect your repositories
            <br className="devpilot-login__desktop-break" />
            and start using DevPilot.
          </p>
        </header>

        <button
          type="button"
          className={`devpilot-login__github-button ${
            isConnecting ? "is-connecting" : ""
          }`}
          onClick={handleGitHubLogin}
          disabled={isConnecting}
          aria-busy={isConnecting}
        >
          {isConnecting ? (
            <>
              <Loader2
                size={24}
                className="devpilot-login__github-button-spinner"
                aria-hidden="true"
              />
              <span>Connecting to GitHub…</span>
            </>
          ) : (
            <>
              <FaGithub size={28} aria-hidden="true" />
              <span>Continue with GitHub</span>
            </>
          )}
        </button>

        {isConnecting && (
          <p className="devpilot-login__redirect-note" role="status" aria-live="polite">
            Redirecting you securely to GitHub…
          </p>
        )}

        <div className="devpilot-login__divider" aria-hidden="true">
          <span />
          <strong>or</strong>
          <span />
        </div>

        <div className={`devpilot-login__security ${isConnecting ? "is-muted" : ""}`}>
          <div className="devpilot-login__security-row">
            <div className="devpilot-login__security-icon devpilot-login__security-icon--green">
              <LockKeyhole size={28} strokeWidth={1.9} aria-hidden="true" />
            </div>

            <div>
              <p>We only access the repositories you authorize.</p>
              <span>Your GitHub credentials are never stored.</span>
            </div>
          </div>

          <div className="devpilot-login__security-separator" />

          <div className="devpilot-login__security-row">
            <div className="devpilot-login__security-icon devpilot-login__security-icon--purple">
              <ShieldCheck size={29} strokeWidth={1.8} aria-hidden="true" />
            </div>

            <div>
              <p>
                By continuing, you agree to allow DevPilot to access
                <br className="devpilot-login__desktop-break" />
                your selected GitHub repositories.
              </p>
            </div>
          </div>
        </div>
      </section>

      <nav
        className="devpilot-login__steps"
        aria-label="GitHub connection progress"
      >
        {steps.map(({ label, icon: Icon, active }, index) => (
          <div className="devpilot-login__step-group" key={label}>
            <div
              className={`devpilot-login__step ${active ? "is-active" : ""}`}
            >
              <Icon size={29} strokeWidth={1.8} aria-hidden="true" />
            </div>

            <span>{label}</span>

            {index < steps.length - 1 && (
              <div className="devpilot-login__step-arrow" aria-hidden="true">
                <span />
                <span />
              </div>
            )}
          </div>
        ))}
      </nav>
    </main>
  );
}
