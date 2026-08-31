import { ArrowLeft, ArrowRight, Check, Rocket } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { OnboardingFrame } from "../components/OnboardingFrame";
import "../styles/ready.css";

const completedItems = ["GitHub Connected", "Repository Selected", "Permissions Granted", "Configuration Saved"];

export default function ReadyPage() {
  const navigate = useNavigate();
  return (
    <OnboardingFrame currentStep={5} className="ready-page">
      <header className="onboarding-page-header">
        <h1>You’re Ready to Go!</h1>
        <p>Your DevPilot project is configured and ready to use.</p>
      </header>

      <section className="ready-card" aria-label="Onboarding completed">
        <div className="ready-check"><Check size={50} strokeWidth={2.5} aria-hidden="true" /></div>
        <div className="ready-items">
          {completedItems.map((item) => <div key={item}><span><Check size={13} aria-hidden="true" /></span>{item}</div>)}
        </div>
      </section>

      <div className="ready-message">
        <Rocket size={28} aria-hidden="true" />
        <p>DevPilot is ready to help you analyze issues<br />and improve your development workflow.</p>
      </div>

      <footer className="onboarding-actions">
        <button type="button" className="onboarding-button onboarding-button--back" onClick={() => navigate("/onboarding/project-configuration")}>
          <ArrowLeft size={17} aria-hidden="true" /> Back
        </button>
        <button type="button" className="onboarding-button onboarding-button--primary" onClick={() => navigate("/dashboard")}>
          Go to Dashboard <ArrowRight size={17} aria-hidden="true" />
        </button>
      </footer>
    </OnboardingFrame>
  );
}
