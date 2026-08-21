import { agents } from "../data/landing.data";
import { SectionHeading } from "./SectionHeading";

export function AIAgentsSection() {
  return (
    <section className="landing-section landing-agents">
      <div className="landing-container">
        <SectionHeading
          title="AI Agents Working Together"
          description="DevPilot uses specialized AI agents, coordinated through LangGraph, to handle different stages of software development."
        />

        <div className="landing-agent-grid">
          {agents.map(({ title, description, icon: Icon, iconClassName }) => (
            <article className="landing-card landing-agent-card" key={title}>
              <div className={`landing-agent-icon ${iconClassName}`}>
                <Icon size={31} strokeWidth={1.7} aria-hidden="true" />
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
