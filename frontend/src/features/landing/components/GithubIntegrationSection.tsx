import { CheckCircle2 } from "lucide-react";
import { FaGithub } from "react-icons/fa";
import { githubBenefits } from "../data/landing.data";
import githubImage from "../../../assets/github-integration.png";

export function GithubIntegrationSection() {
  return (
    <section id="about" className="landing-section landing-github-section">
      <div className="landing-container">
        <div className="landing-github-panel">
          <div className="landing-github-panel__visual">
            <img src={githubImage} alt="GitHub repository integration with DevPilot" />
          </div>

          <div className="landing-github-panel__content">
            <h2>Connect Your GitHub Repository</h2>
            <p>
              Give DevPilot access to selected repositories and let the
              AI understand your existing codebase and development workflow.
            </p>

            <ul className="landing-check-list">
              {githubBenefits.map((benefit) => (
                <li key={benefit}>
                  <CheckCircle2 size={16} aria-hidden="true" />
                  <span>{benefit}</span>
                </li>
              ))}
            </ul>

            <a className="landing-button landing-button--gradient" href="/login">
              <FaGithub size={19} aria-hidden="true" />
              <span>Connect GitHub</span>
            </a>
          </div>
        </div>
      </div>
    </section>
  );
}
