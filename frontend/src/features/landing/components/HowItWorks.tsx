import { ArrowRight } from "lucide-react";
import { workflow } from "../data/landing.data";
import { SectionHeading } from "./SectionHeading";

export function HowItWorks() {
  return (
    <section id="how-it-works" className="landing-section landing-workflow">
      <div className="landing-container">
        <SectionHeading
          title="How It Works"
          description="From issue to intelligent engineering output."
        />

        <div className="landing-workflow-grid">
          {workflow.map(({ step, title, description, icon: Icon, iconClassName }, index) => (
            <div className="landing-workflow-item" key={title}>
              <article className="landing-workflow-card">
                <span className="landing-step-number">{step}</span>
                <div className={`landing-card-icon landing-workflow-icon ${iconClassName}`}>
                  <Icon size={28} strokeWidth={1.8} aria-hidden="true" />
                </div>
              </article>

              <h3>{title}</h3>
              <p>{description}</p>

              {index < workflow.length - 1 && (
                <ArrowRight className="landing-workflow-arrow" size={25} aria-hidden="true" />
              )}
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
