import { Code2 } from "lucide-react";
import { FaGithub, FaLinkedinIn, FaTwitter } from "react-icons/fa";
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
              <a href="#" aria-label="GitHub"><FaGithub size={16} /></a>
              <a href="#" aria-label="Twitter"><FaTwitter size={16} /></a>
              <a href="#" aria-label="LinkedIn"><FaLinkedinIn size={16} /></a>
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
            <h3>Resources</h3>
            <a href="#about">Documentation</a>
            <a href="#about">GitHub</a>
            <a href="#about">Privacy Policy</a>
            <a href="#about">Contact</a>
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
