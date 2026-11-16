import { ArrowRight, Database, Loader2, LockKeyhole, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { FaGithub } from "react-icons/fa";
import logoSrc from "../../../assets/devpilot-logo.png";
import loginIllustration from "../../../assets/login-github-ai-illustration.png";
import { getGitHubLoginUrl } from "../api/authApi";
import { consumeSessionNotice } from "../utils/sessionNotice";
import "../styles/login.css";

const assurances = [
  { title: "Secure OAuth handoff", description: "GitHub authenticates you; DevPilot never receives your GitHub password.", icon: ShieldCheck, tone: "purple" },
  { title: "Public and private repository discovery", description: "Sign-in requests GitHub's repo scope so DevPilot can discover repositories you authorize.", icon: Database, tone: "blue" },
  { title: "Validated project configuration", description: "Choose a repository and verify its branch before AI work begins.", icon: LockKeyhole, tone: "green" },
] as const;

export default function LoginPage() {
  const [isConnecting, setIsConnecting] = useState(false);
  const [online, setOnline] = useState(() => typeof navigator === "undefined" || navigator.onLine);
  const [sessionNotice] = useState(() => consumeSessionNotice());

  useEffect(() => {
    const handleOnline = () => setOnline(true);
    const handleOffline = () => { setOnline(false); setIsConnecting(false); };
    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);
    return () => {
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("offline", handleOffline);
    };
  }, []);

  const handleGitHubLogin = () => {
    if (isConnecting || !online) return;
    setIsConnecting(true);
    window.location.assign(getGitHubLoginUrl());
  };

  return (
    <main className="devpilot-login devpilot-login--entering">
      <header className="devpilot-login__topbar">
        <a className="devpilot-login__topbar-brand" href="/" aria-label="DevPilot home">
          <img src={logoSrc} alt="DevPilot" /><span>AI</span>
        </a>
        <p>New to DevPilot? <a href="/#how-it-works">Learn more <ArrowRight size={15} aria-hidden="true" /></a></p>
      </header>

      <div className="devpilot-login__layout">
        <div className="devpilot-login__primary">
          <section className="devpilot-login__card" aria-labelledby="login-title">
            <div className="devpilot-login__brand-row" aria-hidden="true"><img src={logoSrc} alt="" /><span>AI</span></div>
            <header className="devpilot-login__header">
              <h1 id="login-title">Connect your <span>GitHub</span> account</h1>
              <p>Authorize DevPilot through GitHub to synchronize public and private repositories and begin a human-reviewed AI engineering workflow.</p>
            </header>

            {sessionNotice && <p className="devpilot-login__session-notice" role="alert">{sessionNotice}</p>}
            {!online && <p className="devpilot-login__session-notice" role="alert">No internet connection. Reconnect before continuing with GitHub.</p>}

            <button type="button" className={`devpilot-login__github-button${isConnecting ? " is-connecting" : ""}`} onClick={handleGitHubLogin} disabled={isConnecting || !online} aria-busy={isConnecting}>
              {isConnecting ? <Loader2 className="devpilot-login__spinner" size={23} aria-hidden="true" /> : <FaGithub size={24} aria-hidden="true" />}
              <span>{isConnecting ? "Connecting to GitHub…" : "Continue with GitHub · public + private"}</span>
              {!isConnecting && <ArrowRight size={19} aria-hidden="true" />}
            </button>
            <p className="devpilot-login__scope-disclosure">
              GitHub&apos;s <code>repo</code> scope covers public and private repositories and may include read/write capabilities allowed to your account. DevPilot still requires separate human approval and an explicit <code>PUBLISH</code> confirmation before any GitHub publication.
            </p>
            {isConnecting && <p className="devpilot-login__redirect-note" role="status" aria-live="polite">Redirecting securely to GitHub…</p>}

            <div className="devpilot-login__assurances">
              {assurances.map(({ title, description, icon: Icon, tone }) => (
                <div className="devpilot-login__assurance" key={title}>
                  <span className={`devpilot-login__assurance-icon is-${tone}`}><Icon size={22} aria-hidden="true" /></span>
                  <span><strong>{title}</strong><small>{description}</small></span>
                </div>
              ))}
            </div>
          </section>

          <ol className="devpilot-login__journey" aria-label="Onboarding progress">
            <li className="is-current"><span>01</span><strong>Connect GitHub</strong></li>
            <li><span>02</span><strong>Select repository</strong></li>
            <li><span>03</span><strong>Configure project</strong></li>
          </ol>
        </div>

        <aside className="devpilot-login__visual" aria-label="Conceptual GitHub to DevPilot connection">
          <img src={loginIllustration} alt="Conceptual GitHub repositories connected to an AI engineering assistant" />
        </aside>
      </div>
    </main>
  );
}
