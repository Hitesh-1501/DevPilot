import {
  ArrowLeft,
  ArrowRight,
  ChevronDown,
  FileCode2,
  GitBranch,
  Sparkles,
  Zap,
} from "lucide-react";
import { useState } from "react";
import logoSrc from "../../../assets/devpilot-logo.png";
import "../styles/configuration.css";

const branches = ["main", "develop", "master"];

interface SettingRowProps {
  icon: React.ReactNode;
  iconTone: "purple" | "cyan";
  title: string;
  description: string;
  children: React.ReactNode;
}

function SettingRow({
  icon,
  iconTone,
  title,
  description,
  children,
}: SettingRowProps) {
  return (
    <div className="devpilot-config__row">
      <div
        className={`devpilot-config__setting-icon devpilot-config__setting-icon--${iconTone}`}
      >
        {icon}
      </div>

      <div className="devpilot-config__setting-copy">
        <h2>{title}</h2>
        <p>{description}</p>
      </div>

      <div className="devpilot-config__control">{children}</div>
    </div>
  );
}

function Toggle({
  checked,
  onChange,
  label,
}: {
  checked: boolean;
  onChange: (value: boolean) => void;
  label: string;
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      className={`devpilot-config__toggle ${checked ? "is-on" : ""}`}
      onClick={() => onChange(!checked)}
    >
      <span />
    </button>
  );
}

const steps = [
  { number: 1, label: "GitHub Connected", complete: true },
  { number: 2, label: "Repository Access", complete: true },
  { number: 3, label: "Permissions", complete: true },
  { number: 4, label: "Configuration", active: true },
  { number: 5, label: "Ready to Go" },
];

export default function ConfigurationPage() {
  const [branch, setBranch] = useState("main");
  const [aiAnalysis, setAiAnalysis] = useState(true);
  const [issueAnalysis, setIssueAnalysis] = useState(true);
  const [draftPullRequests, setDraftPullRequests] = useState(true);

  return (
    <main className="devpilot-config">
      <section className="devpilot-config__shell">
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
                  step.complete ? "is-complete" : "",
                  step.active ? "is-active" : "",
                ].join(" ")}
              >
                {step.complete ? "✓" : step.number}
              </div>

              <span>{step.label}</span>

              {index < steps.length - 1 && (
                <div className="devpilot-config__progress-line" />
              )}
            </div>
          ))}
        </nav>

        <header className="devpilot-config__header">
          <h1>Project Configuration</h1>
          <p>
            Choose a few basic settings for how DevPilot should work with your
            repository.
          </p>
        </header>

        <section
          className="devpilot-config__panel"
          aria-label="Project settings"
        >
          <SettingRow
            icon={<GitBranch size={28} strokeWidth={1.8} />}
            iconTone="purple"
            title="Default Branch"
            description="DevPilot will use this branch as the default branch."
          >
            <label className="devpilot-config__select">
              <span className="sr-only">Default branch</span>
              <select
                value={branch}
                onChange={(event) => setBranch(event.target.value)}
              >
                {branches.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </select>
              <ChevronDown size={18} aria-hidden="true" />
            </label>
          </SettingRow>

          <SettingRow
            icon={<Sparkles size={28} strokeWidth={1.8} />}
            iconTone="cyan"
            title="AI Analysis"
            description="Enable AI-powered repository and issue analysis."
          >
            <Toggle
              checked={aiAnalysis}
              onChange={setAiAnalysis}
              label="Enable AI Analysis"
            />
          </SettingRow>

          <SettingRow
            icon={<Zap size={28} strokeWidth={1.8} />}
            iconTone="purple"
            title="Automatic Issue Analysis"
            description="Analyze selected GitHub issues automatically."
          >
            <Toggle
              checked={issueAnalysis}
              onChange={setIssueAnalysis}
              label="Enable Automatic Issue Analysis"
            />
          </SettingRow>

          <SettingRow
            icon={<FileCode2 size={28} strokeWidth={1.8} />}
            iconTone="cyan"
            title="Draft Pull Requests"
            description="Create pull requests as drafts so you can review changes before merging."
          >
            <Toggle
              checked={draftPullRequests}
              onChange={setDraftPullRequests}
              label="Enable Draft Pull Requests"
            />
          </SettingRow>
        </section>

        <footer className="devpilot-config__actions">
          <button
            type="button"
            className="devpilot-config__back"
            onClick={() => window.history.back()}
          >
            <ArrowLeft size={19} aria-hidden="true" />
            <span>Back</span>
          </button>

          <button type="button" className="devpilot-config__continue">
            <span>Continue</span>
            <ArrowRight size={19} aria-hidden="true" />
          </button>
        </footer>
      </section>
    </main>
  );
}
