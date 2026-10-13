import { ArrowRight, Sparkles } from "lucide-react";
import { FaGithub } from "react-icons/fa";
import { technologyStack } from "../data/landing.data";
import heroImage from "../../../assets/landing-hero-illustration.png";

export function HeroSection() {
  return (
    <section id="home" className="landing-hero">
      <div className="landing-container landing-hero__grid">
        <div className="landing-hero__content">
          <div className="landing-eyebrow">
            <Sparkles size={14} aria-hidden="true" />
            <span>AI-Powered Development Platform</span>
          </div>

          <h1 className="landing-hero__title">
            Build Better
            <br />
            Software with <span>AI.</span>
          </h1>

          <p className="landing-hero__description">
            DevPilot connects your GitHub repository with AI agents
            to analyze issues, plan engineering tasks, review code,
            and improve your development workflow.
          </p>

          <div className="landing-hero__actions">
            <a className="landing-button landing-button--gradient landing-button--hero" href="/login">
              <FaGithub size={19} aria-hidden="true" />
              <span>Connect GitHub</span>
            </a>

            <a className="landing-button landing-button--outline landing-button--hero" href="#features">
              <span>Learn More</span>
              <ArrowRight size={18} aria-hidden="true" />
            </a>
          </div>

          <div className="landing-built-with" aria-label="Built with React, FastAPI, LangGraph and GitHub">
            <span className="landing-built-with__label">Built with</span>
            {technologyStack.map(({ label, icon: Icon, className }) => (
              <span className={`landing-stack-item ${className}`} key={label}>
                <Icon size={16} aria-hidden="true" />
                <span>{label}</span>
              </span>
            ))}
          </div>
        </div>

        <div className="landing-hero__visual">
          <div className="landing-hero__visual-glow" />
          <img
            src={heroImage}
            alt="Conceptual DevPilot interface linking GitHub issues to an AI engineering workflow"
            className="landing-hero__image"
          />
        </div>
      </div>
    </section>
  );
}
