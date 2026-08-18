import { useNavigate } from "react-router-dom";
import { Check, Info, ArrowLeft, ArrowRight } from "lucide-react";
import { FaGithub } from "react-icons/fa";

import { useAuthStore } from "../../../store/authStore";

export default function GitHubConnectedPage() {
  const navigate = useNavigate();

  const user = useAuthStore((state) => state.user);

  return (
    <main className="onboarding">
      <section className="onboarding__content">
        <header className="onboarding__header">
          <h1>GitHub Connected</h1>

          <p>Your GitHub account is successfully connected to DevPilot.</p>
        </header>

        <section className="github-connected-card">
          <div className="github-connected-card__avatar">
            {user?.avatar_url ? (
              <img src={user.avatar_url} alt="" />
            ) : (
              <FaGithub aria-hidden="true" />
            )}

            <span className="github-connected-card__success">
              <Check size={15} />
            </span>
          </div>

          <div className="github-connected-card__details">
            <h2>GitHub Account Connected</h2>

            <span className="github-connected-card__label">Account</span>

            <strong>{user?.name ?? user?.email ?? "GitHub user"}</strong>

            <p>GitHub account connected successfully.</p>
          </div>
        </section>

        <div className="onboarding__notice">
          <Info size={17} />

          <span>DevPilot will only access repositories that you choose.</span>
        </div>

        <footer className="onboarding__actions">
          <button type="button" onClick={() => navigate("/login")}>
            <ArrowLeft size={16} />
            Back
          </button>

          <button
            type="button"
            onClick={() => navigate("/onboarding/repository-access")}
          >
            Continue
            <ArrowRight size={16} />
          </button>
        </footer>
      </section>
    </main>
  );
}
