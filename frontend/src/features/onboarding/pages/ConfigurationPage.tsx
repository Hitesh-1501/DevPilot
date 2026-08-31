import { ArrowLeft, ArrowRight, CircleCheck, Info } from "lucide-react";
import { FaGithub } from "react-icons/fa";
import { useNavigate } from "react-router-dom";
import logoSrc from "../../../assets/devpilot-logo.png";
import "../styles/configuration.css";

const steps = [
  { number: 1, label: "GitHub Connected", active: true },
  { number: 2, label: "Repository Access" },
  { number: 3, label: "Permissions" },
  { number: 4, label: "Configuration" },
  { number: 5, label: "Ready to Go" },
];

export default function ConfigurationPage() {
  const navigate = useNavigate();

  return (
    <main className="devpilot-config">
      <section
        className="devpilot-config__shell"
        aria-labelledby="github-connected-title"
      >
        <header className="devpilot-config__brand">
          <img src={logoSrc} alt="DevPilot" />
        </header>

        <nav
          className="devpilot-config__progress"
          aria-label="GitHub onboarding progress"
        >
          {steps.map((step, index) => (
            <div className="devpilot-config__progress-item" key={step.label}>
              <div
                className={[
                  "devpilot-config__progress-circle",
                  step.active ? "is-active" : "",
                ].join(" ")}
              >
                {step.number}
              </div>

              <span>{step.label}</span>

              {index < steps.length - 1 && (
                <div className="devpilot-config__progress-line" aria-hidden="true" />
              )}
            </div>
          ))}
        </nav>

        <header className="devpilot-config__header">
          <h1 id="github-connected-title">GitHub Connected</h1>
          <p>Your GitHub account is successfully connected to DevPilot.</p>
        </header>

        <section
          className="devpilot-config__github-card"
          aria-label="GitHub account connected"
        >
          <div className="devpilot-config__github-avatar">
            <FaGithub aria-hidden="true" />
            <span className="devpilot-config__success-badge" aria-hidden="true">
              <CircleCheck size={24} fill="currentColor" strokeWidth={2.2} />
            </span>
          </div>

          <div className="devpilot-config__github-copy">
            <h2>GitHub Account Connected</h2>
            <p className="devpilot-config__username">Username</p>
            <p className="devpilot-config__status">
              GitHub account connected successfully.
            </p>
          </div>
        </section>

        <div className="devpilot-config__notice" role="note">
          <Info size={20} aria-hidden="true" />
          <span>DevPilot will only access repositories that you choose.</span>
        </div>

        <footer className="devpilot-config__actions">
          <button
            type="button"
            className="devpilot-config__back"
            onClick={() => navigate("/login")}
          >
            <ArrowLeft size={18} aria-hidden="true" />
            <span>Back</span>
          </button>

          <button
            type="button"
            className="devpilot-config__continue"
            onClick={() => navigate("/onboarding/repository-access")}
          >
            <span>Continue</span>
            <ArrowRight size={18} aria-hidden="true" />
          </button>
        </footer>
      </section>
    </main>
  );
}
