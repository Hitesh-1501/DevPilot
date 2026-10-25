import { BrainCircuit, Code2, GitBranch, ShieldCheck, Sparkles } from "lucide-react";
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
      <div className="devpilot-splash__ambient devpilot-splash__ambient--blue" />
      <div className="devpilot-splash__grid" aria-hidden="true" />
      <div className="devpilot-splash__beam" aria-hidden="true" />

      <div className="devpilot-splash__content">
        <span className="devpilot-splash__eyebrow"><Sparkles size={13} aria-hidden="true" /> AI engineering execution platform</span>

        <div className="devpilot-splash__stage" aria-hidden="true">
          <span className="devpilot-splash__orbit devpilot-splash__orbit--outer" />
          <span className="devpilot-splash__orbit devpilot-splash__orbit--inner" />
          <span className="devpilot-splash__signal devpilot-splash__signal--repository"><GitBranch size={17} /></span>
          <span className="devpilot-splash__signal devpilot-splash__signal--analysis"><BrainCircuit size={17} /></span>
          <span className="devpilot-splash__signal devpilot-splash__signal--code"><Code2 size={17} /></span>
          <span className="devpilot-splash__signal devpilot-splash__signal--safety"><ShieldCheck size={17} /></span>
          <span className="devpilot-splash__core-glow" />
          <span className="devpilot-splash__core"><Sparkles size={25} /></span>
        </div>

        <div className="devpilot-splash__brand">
          <img src={logoSrc} alt="DevPilot" className="devpilot-splash__logo" />
          <span className="devpilot-splash__ai-badge">AI</span>
        </div>

        <p className="devpilot-splash__tagline">From issue context to reviewable engineering work.</p>

        <div className="devpilot-splash__progress" role="progressbar" aria-label="Preparing DevPilot workspace">
          <span className="devpilot-splash__progress-track" />
          <span className="devpilot-splash__progress-fill" />
        </div>

        <p className="devpilot-splash__loading">
          <span className="devpilot-splash__loading-pulse" aria-hidden="true" />
          Preparing your workspace<span className="devpilot-splash__dots" aria-hidden="true" />
        </p>

        <div className="devpilot-splash__principles" aria-hidden="true">
          <span>Repository-aware</span><i />
          <span>Human-controlled</span><i />
          <span>Evidence-first</span>
        </div>
      </div>
    </main>
  );
}
