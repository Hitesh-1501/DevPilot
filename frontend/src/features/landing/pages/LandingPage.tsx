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
  return (
    <div className="landing-page">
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
