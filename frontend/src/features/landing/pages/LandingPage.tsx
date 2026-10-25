import { useEffect, useRef } from "react";
import { LandingNavbar } from "../components/LandingNavbar";
import { HeroSection } from "../components/HeroSection";
import { FeatureSection } from "../components/FeatureSection";
import { HowItWorks } from "../components/HowItWorks";
import { AIAgentsSection } from "../components/AIAgentsSection";
import { GithubIntegrationSection } from "../components/GithubIntegrationSection";
import { FinalCTA } from "../components/FinalCTA";
import { LandingFooter } from "../components/LandingFooter";
import "../styles/landing.css";

export function LandingPage() {
  const pageRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const root = pageRef.current;
    if (!root) return;
    const items = Array.from(root.querySelectorAll<HTMLElement>(".landing-card, .landing-workflow-item, .landing-github-panel, .landing-final-cta__panel"));
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    root.classList.add("is-motion-ready");
    if (reduceMotion || !("IntersectionObserver" in window)) {
      items.forEach((item) => item.classList.add("is-revealed"));
      return;
    }
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        (entry.target as HTMLElement).classList.add("is-revealed");
        observer.unobserve(entry.target);
      });
    }, { rootMargin: "0px 0px -8%", threshold: 0.12 });
    items.forEach((item) => observer.observe(item));
    return () => observer.disconnect();
  }, []);

  return (
    <div ref={pageRef} className="landing-page">
      <LandingNavbar />
      <main>
        <HeroSection />
        <FeatureSection />
        <HowItWorks />
        <AIAgentsSection />
        <GithubIntegrationSection />
        <FinalCTA />
      </main>
      <LandingFooter />
    </div>
  );
}

export default LandingPage;
