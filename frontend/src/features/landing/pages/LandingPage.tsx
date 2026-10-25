import { useEffect, useRef, useState, type MouseEvent as ReactMouseEvent } from "react";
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
  const [activeSection, setActiveSection] = useState("home");

  const handlePageNavigation = (event: ReactMouseEvent<HTMLDivElement>) => {
    const anchor = (event.target as HTMLElement).closest<HTMLAnchorElement>('a[href^="#"]');
    if (!anchor) return;

    const targetId = anchor.getAttribute("href")?.slice(1);
    const target = targetId ? document.getElementById(targetId) : null;
    if (!target) return;

    event.preventDefault();
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    target.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
    window.history.replaceState(null, "", `#${targetId}`);
    setActiveSection(targetId);
  };

  useEffect(() => {
    const root = pageRef.current;
    if (!root) return;
    const items = Array.from(root.querySelectorAll<HTMLElement>(
      ".landing-section-heading, .landing-card, .landing-workflow-item, .landing-github-panel, .landing-final-cta__panel, .landing-footer__grid",
    ));
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    root.querySelectorAll<HTMLElement>(".landing-feature-grid, .landing-workflow-grid, .landing-agent-grid").forEach((group) => {
      Array.from(group.children).forEach((item, index) => {
        (item as HTMLElement).style.setProperty("--landing-reveal-order", String(index));
      });
    });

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

  useEffect(() => {
    const root = pageRef.current;
    if (!root) return;

    const sectionIds = ["home", "features", "how-it-works", "about"];
    let frame = 0;
    let currentSection = "home";

    const updateScrollState = () => {
      frame = 0;
      const scrollable = Math.max(document.documentElement.scrollHeight - window.innerHeight, 1);
      const progress = Math.min(Math.max(window.scrollY / scrollable, 0), 1);
      root.style.setProperty("--landing-scroll-progress", String(progress));

      const marker = Math.min(window.innerHeight * 0.34, 220);
      let nextSection = "home";
      sectionIds.forEach((id) => {
        const section = document.getElementById(id);
        if (section && section.getBoundingClientRect().top <= marker) nextSection = id;
      });

      if (nextSection !== currentSection) {
        currentSection = nextSection;
        setActiveSection(nextSection);
      }
    };

    const requestUpdate = () => {
      if (frame) return;
      frame = window.requestAnimationFrame(updateScrollState);
    };

    updateScrollState();
    window.addEventListener("scroll", requestUpdate, { passive: true });
    window.addEventListener("resize", requestUpdate);
    return () => {
      window.removeEventListener("scroll", requestUpdate);
      window.removeEventListener("resize", requestUpdate);
      if (frame) window.cancelAnimationFrame(frame);
    };
  }, []);

  return (
    <div ref={pageRef} className="landing-page" onClick={handlePageNavigation}>
      <div className="landing-scroll-progress" aria-hidden="true" />
      <LandingNavbar activeSection={activeSection} />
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
