import { Code2 } from "lucide-react";
import { FaGithub } from "react-icons/fa";
import logoSrc from "../../../assets/devpilot-logo.png";

export function LandingFooter() {
  return (
    <footer className="landing-footer">
      <div className="landing-container">
        <div className="landing-footer__grid">
          <div className="landing-footer__brand">
            <a href="#home" aria-label="DevPilot home">
              <img src={logoSrc} alt="DevPilot" />
            </a>
            <p>AI Engineering Execution Platform</p>

            <div className="landing-socials" aria-label="Social links">
              <a href="https://github.com/Hitesh-1501/DevPilot" target="_blank" rel="noreferrer" aria-label="DevPilot source on GitHub"><FaGithub size={16} /></a>
            </div>
          </div>

          <div className="landing-footer__column">
            <h3>Quick Links</h3>
            <a href="#home">Home</a>
            <a href="#features">Features</a>
            <a href="#how-it-works">How It Works</a>
            <a href="#about">About</a>
          </div>

          <div className="landing-footer__column">
            <h3>Start</h3>
            <a href="/login">Connect GitHub</a>
            <a href="https://github.com/Hitesh-1501/DevPilot" target="_blank" rel="noreferrer">Source code</a>
          </div>

          <div className="landing-developer-card">
            <Code2 size={23} aria-hidden="true" />
            <div>
              <strong>Built by Developers</strong>
              <span>for Developers.</span>
            </div>
          </div>
        </div>

        <div className="landing-footer__bottom">
          <span>© 2026 DevPilot. College Project.</span>
        </div>
      </div>
    </footer>
  );
}
