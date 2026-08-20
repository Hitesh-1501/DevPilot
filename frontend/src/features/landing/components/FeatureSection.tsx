import { features } from "../data/landing.data";
import { SectionHeading } from "./SectionHeading";

export function FeatureSection() {
  return (
    <section id="features" className="landing-section landing-features">
      <div className="landing-container">
        <SectionHeading
          title="Everything You Need for AI-Assisted Development"
          description="DevPilot helps automate repetitive engineering tasks while keeping developers in control."
        />

        <div className="landing-feature-grid">
          {features.map(({ title, description, icon: Icon, iconClassName }) => (
            <article className="landing-card landing-feature-card" key={title}>
              <div className={`landing-card-icon ${iconClassName}`}>
                <Icon size={28} strokeWidth={1.8} aria-hidden="true" />
              </div>
              <h3>{title}</h3>
              <p>{description}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
