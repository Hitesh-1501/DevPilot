import { ArrowRight, Rocket } from "lucide-react";

export function FinalCTA() {
  return (
    <section className="landing-section landing-final-cta">
      <div className="landing-container">
        <div className="landing-final-cta__panel">
          <div className="landing-final-cta__icon">
            <Rocket size={44} strokeWidth={1.5} aria-hidden="true" />
          </div>

          <div className="landing-final-cta__content">
            <h2>Ready to Build Smarter?</h2>
            <p>
              Connect your GitHub repository and start exploring
              AI-assisted development with DevPilot.
            </p>
          </div>

          <div className="landing-final-cta__actions">
            <a className="landing-button landing-button--gradient" href="/login">
              Get Started
            </a>
            <a className="landing-button landing-button--outline" href="#how-it-works">
              View Workflow
              <ArrowRight size={17} aria-hidden="true" />
            </a>
          </div>
        </div>
      </div>
    </section>
  );
}
