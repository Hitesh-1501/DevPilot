import { AlertCircle, ArrowLeft, ArrowRight, CircleCheck, LockKeyhole, RefreshCw } from "lucide-react";
import { FaGithub } from "react-icons/fa";
import { useEffect } from "react";
import { useNavigate } from "react-router-dom";

import { OnboardingFrame } from "../components/OnboardingFrame";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { useBrowserBackGuard } from "../hooks/useBrowserBackGuard";
import { useProfileStore } from "../../auth/store/profileStore";
import { ONBOARDING_LEAVE_DIALOG } from "../utils/onboardingExitPolicy";
import "../styles/configuration.css";

export default function ConfigurationPage() {
  const navigate = useNavigate();
  const { showDialog, requestLeave, confirmLeave, cancelLeave } = useBrowserBackGuard();
  const profile = useProfileStore((state) => state.profile);
  const profileStatus = useProfileStore((state) => state.status);
  const ensureProfile = useProfileStore((state) => state.ensureProfile);

  useEffect(() => {
    void ensureProfile();
  }, [ensureProfile]);

  return (
    <OnboardingFrame currentStep={1} className="github-connected" currentStatus={profileStatus === "error" ? "failed" : "active"}>
      <header className="onboarding-page-header" id="github-connected-title-wrap">
        <h1 id="github-connected-title">Connected with GitHub</h1>
        <p>Your GitHub account is successfully connected to DevPilot.</p>
      </header>

      <section
        className={`devpilot-config__github-card${profileStatus === "loading" || profileStatus === "idle" ? " is-loading" : ""}`}
        aria-label="GitHub account connected"
        aria-busy={profileStatus === "loading" || profileStatus === "idle"}
      >
        <div className="devpilot-config__github-visual" aria-hidden="true">
          <div className="devpilot-config__github-avatar">
            {profile?.avatar_url ? (
              <img src={profile.avatar_url} alt="" />
            ) : (
              <FaGithub />
            )}
          </div>
          <span className="devpilot-config__success-badge" aria-hidden="true">
            <CircleCheck size={24} fill="currentColor" strokeWidth={2.2} />
          </span>
        </div>

        <div className="devpilot-config__github-copy">
          {(profileStatus === "loading" || profileStatus === "idle") ? (
            <div className="devpilot-config__identity-skeleton" aria-label="Loading GitHub identity"><span /><span /><span /></div>
          ) : profileStatus === "error" ? (
            <div className="devpilot-config__identity-error" role="alert">
              <AlertCircle size={18} aria-hidden="true" />
              <span><strong>GitHub identity unavailable</strong><small>DevPilot could not load the connected account.</small></span>
              <button type="button" onClick={() => void ensureProfile()}><RefreshCw size={14} aria-hidden="true" /> Retry</button>
            </div>
          ) : (
          <>
          <div className="devpilot-config__account-heading">
            <div>
              <h2>{profile?.name || profile?.username || "GitHub account"}</h2>
              <p className="devpilot-config__username">
                {profile ? `@${profile.username}` : "GitHub account"}
              </p>
            </div>
            <span className="devpilot-config__connected"><CircleCheck size={15} /> Connected with GitHub</span>
          </div>
          {profile?.email && <p className="devpilot-config__status">{profile.email}</p>}
          </>
          )}
        </div>
      </section>

      <div className="devpilot-config__notice" role="note">
        <LockKeyhole size={20} aria-hidden="true" />
        <span>
          GitHub controls the repositories available to this OAuth connection.
          You will choose one repository for this DevPilot project in the next step.
        </span>
      </div>

      <footer className="onboarding-actions">
        <button
          type="button"
          className="onboarding-button onboarding-button--back"
          onClick={requestLeave}
        >
          <ArrowLeft size={18} aria-hidden="true" />
          <span>Back</span>
        </button>

        <button
          type="button"
          className="onboarding-button onboarding-button--primary"
          onClick={() => navigate("/onboarding/repository-access")}
          disabled={profileStatus !== "ready"}
        >
          <span>Continue</span>
          <ArrowRight size={18} aria-hidden="true" />
        </button>
      </footer>

      <ConfirmDialog
        open={showDialog}
        title={ONBOARDING_LEAVE_DIALOG.title}
        message={ONBOARDING_LEAVE_DIALOG.message}
        confirmLabel={ONBOARDING_LEAVE_DIALOG.confirmLabel}
        cancelLabel={ONBOARDING_LEAVE_DIALOG.cancelLabel}
        onConfirm={confirmLeave}
        onCancel={cancelLeave}
      />
    </OnboardingFrame>
  );
}
