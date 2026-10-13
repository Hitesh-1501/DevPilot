import { ArrowRight, Loader2, LockKeyhole, ShieldCheck } from "lucide-react";
import { useState } from "react";
import { FaGithub } from "react-icons/fa";
import logoSrc from "../../../assets/devpilot-logo.png";
import { getGitHubLoginUrl } from "../api/authApi";
import "../styles/login.css";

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
            <br className="devpilot-login__desktop-break" />{" "}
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
                <br className="devpilot-login__desktop-break" />{" "}
                your selected GitHub repositories.
              </p>
            </div>
          </div>
        </div>
      </section>

      <aside className="devpilot-login__journey" aria-label="Getting started">
        <span>01 <strong>Connect GitHub</strong></span><ArrowRight size={16} aria-hidden="true" />
        <span>02 <strong>Select repository</strong></span><ArrowRight size={16} aria-hidden="true" />
        <span>03 <strong>Configure project</strong></span>
      </aside>
    </main>
  );
}
