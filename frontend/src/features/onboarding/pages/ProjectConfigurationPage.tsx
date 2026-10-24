import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Bell,
  Database,
  GitBranch,
  LoaderCircle,
  ShieldCheck,
} from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { queryClient } from "../../../app/queryClient";
import { profileQueryKeys } from "../../application/hooks/useProfileData";

import { OnboardingFrame } from "../components/OnboardingFrame";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { SaveProgressOverlay } from "../components/SaveProgressOverlay";
import { RepositoryReadyDialog } from "../components/RepositoryReadyDialog";
import { useBrowserBackGuard } from "../hooks/useBrowserBackGuard";
import {
  getAllRepositoryBranches,
  getRepositoryConfiguration,
  saveRepositoryConfiguration,
  validateRepositoryConfiguration,
  type GitHubBranch,
} from "../api/githubApi";
import { useOnboardingStore } from "../store/onboardingStore";
import "../styles/project-configuration.css";

function getApiErrorMessage(error: unknown): string {
  const response = (
    error as {
      response?: { data?: { message?: string; detail?: string } };
    }
  )?.response;

  return (
    response?.data?.message ??
    response?.data?.detail ??
    "Unable to save the project configuration. Please try again."
  );
}

export default function ProjectConfigurationPage() {
  const navigate = useNavigate();
  const { showDialog, confirmLeave, cancelLeave } = useBrowserBackGuard();

  const configuration = useOnboardingStore((state) => state.configuration);
  const selectedRepository = useOnboardingStore(
    (state) => state.selectedRepository,
  );
  const setConfiguration = useOnboardingStore(
    (state) => state.setConfiguration,
  );
  const setConfigurationSaved = useOnboardingStore(
    (state) => state.setConfigurationSaved,
  );
  const setOnboardingCompleted = useOnboardingStore(
    (state) => state.setOnboardingCompleted,
  );

  const [branches, setBranches] = useState<GitHubBranch[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showSaveConfirm, setShowSaveConfirm] = useState(false);
  const [showSuccess, setShowSuccess] = useState(false);
  const [saveProgress, setSaveProgress] = useState(0);
  const [saveStatusLabel, setSaveStatusLabel] = useState(
    "Applying your settings…",
  );

  useEffect(() => {
    if (!selectedRepository) {
      navigate("/onboarding/repository-access", { replace: true });
      return;
    }

    let mounted = true;

    const loadConfigurationData = async () => {
      setLoading(true);
      setError(null);

      try {
        const [branchItems, savedConfiguration] = await Promise.all([
          getAllRepositoryBranches(selectedRepository.id),
          getRepositoryConfiguration(selectedRepository.id),
        ]);

        if (!mounted) return;

        setBranches(branchItems);

        setConfiguration({
          defaultBranch:
            savedConfiguration.configured_branch ??
            selectedRepository.default_branch ??
            branchItems[0]?.name ??
            "",
          aiAnalysis: savedConfiguration.ai_analysis_enabled,
          automaticIssueAnalysis:
            savedConfiguration.automatic_issue_analysis_enabled,
          draftPullRequests:
            savedConfiguration.draft_pull_requests_enabled,
          workflowNotifications:
            savedConfiguration.workflow_notifications_enabled,
        });
      } catch {
        try {
          const branchItems = await getAllRepositoryBranches(
            selectedRepository.id,
          );

          if (!mounted) return;

          setBranches(branchItems);
          setConfiguration({
            defaultBranch:
              selectedRepository.default_branch ??
              branchItems[0]?.name ??
              "",
          });
        } catch {
          if (mounted) {
            setError("Unable to load repository branches.");
          }
        }
      } finally {
        if (mounted) setLoading(false);
      }
    };

    void loadConfigurationData();

    return () => {
      mounted = false;
    };
  }, [navigate, selectedRepository, setConfiguration]);

  const handleSaveClick = () => {
    if (!selectedRepository) return;

    if (!configuration.defaultBranch.trim()) {
      setError("Select a default branch before continuing.");
      return;
    }

    setError(null);
    setShowSaveConfirm(true);
  };

  const runSaveFlow = async () => {
    setShowSaveConfirm(false);

    if (!selectedRepository) return;

    setSaving(true);
    setSaveProgress(6);
    setSaveStatusLabel("Applying your settings…");
    setError(null);
    setConfigurationSaved(false);
    setOnboardingCompleted(false);

    // Smoothly animate progress while the request is in flight, so the
    // bar always feels alive rather than jumping straight to 100%.
    const progressTimer = window.setInterval(() => {
      setSaveProgress((current) =>
        current < 82 ? current + 4 + Math.random() * 6 : current,
      );
    }, 220);

    const request = {
      repository_id: selectedRepository.id,
      configured_branch: configuration.defaultBranch,
      ai_analysis_enabled: configuration.aiAnalysis,
      automatic_issue_analysis_enabled: configuration.automaticIssueAnalysis,
      draft_pull_requests_enabled: configuration.draftPullRequests,
      workflow_notifications_enabled: configuration.workflowNotifications,
    };

    try {
      const validation = await validateRepositoryConfiguration(
        selectedRepository.id,
        request,
      );

      if (!validation.valid) {
        window.clearInterval(progressTimer);
        setSaving(false);
        setError(
          validation.errors.length > 0
            ? validation.errors.join(" ")
            : "GitHub permissions do not satisfy the selected configuration.",
        );
        return;
      }

      setSaveStatusLabel("Saving repository configuration…");

      // Validation is intentionally separate from persistence.
      // Ready is reached only after this POST returns successfully.
      await saveRepositoryConfiguration(selectedRepository.id, request);
      void queryClient.invalidateQueries({ queryKey: profileQueryKeys.dashboardRoot });

      window.clearInterval(progressTimer);
      setSaveStatusLabel("All set — taking you to your dashboard…");
      setSaveProgress(100);
      setConfigurationSaved(true);
      setOnboardingCompleted(true);
      window.setTimeout(() => {
        setSaving(false);
        setShowSuccess(true);
      }, 450);
    } catch (requestError) {
      window.clearInterval(progressTimer);
      setSaving(false);
      setSaveProgress(0);
      setError(getApiErrorMessage(requestError));
    }
  };

  return (
    <OnboardingFrame currentStep={4} className="project-configuration">
      <header className="onboarding-page-header">
        <h1>Project Configuration</h1>
        <p>
          Choose a few basic settings for how DevPilot should work with your
          repository.
        </p>
      </header>

      <section className="configuration-card" aria-label="Project settings">
        <div className="configuration-row">
          <span className="configuration-icon">
            <GitBranch size={21} aria-hidden="true" />
          </span>

          <span className="configuration-copy">
            <strong>Default Branch</strong>
            <small>
              DevPilot will use this branch as the default branch.
            </small>
          </span>

          <select
            aria-label="Default branch"
            value={configuration.defaultBranch}
            onChange={(event) =>
              setConfiguration({ defaultBranch: event.target.value })
            }
            disabled={loading || branches.length === 0 || saving}
          >
            {branches.length === 0 ? (
              <option value="">
                {loading ? "Loading branches..." : "No branch available"}
              </option>
            ) : (
              branches.map((branch) => (
                <option key={branch.name} value={branch.name}>
                  {branch.name}
                </option>
              ))
            )}
          </select>
        </div>

        <div className="configuration-row configuration-row--informational">
          <span className="configuration-icon"><Bell size={21} aria-hidden="true" /></span>
          <span className="configuration-copy">
            <strong>Workflow Notifications</strong>
            <small>Create in-app notifications for plans, coding tasks, validation, workflows, and publication events.</small>
          </span>
          <button
            type="button"
            role="switch"
            aria-checked={configuration.workflowNotifications}
            aria-label="Toggle Workflow Notifications"
            className={`configuration-switch ${configuration.workflowNotifications ? "is-on" : ""}`}
            onClick={() => setConfiguration({ workflowNotifications: !configuration.workflowNotifications })}
            disabled={saving}
          >
            <span />
          </button>
        </div>
        <div className="configuration-row configuration-row--informational">
          <span className="configuration-icon"><ShieldCheck size={21} aria-hidden="true" /></span>
          <span className="configuration-copy">
            <strong>Human approval remains required</strong>
            <small>Code execution and GitHub publication keep their separate approval gates.</small>
          </span>
          <span className="configuration-state">Enforced</span>
        </div>
        <div className="configuration-row configuration-row--informational">
          <span className="configuration-icon"><Database size={21} aria-hidden="true" /></span>
          <span className="configuration-copy">
            <strong>Workflow history</strong>
            <small>Analysis and approval records are retained for safety, recovery, and auditability.</small>
          </span>
          <span className="configuration-state">Required</span>
        </div>
      </section>

      {error && (
        <div className="configuration-error" role="alert">
          <AlertCircle size={17} aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      <footer className="onboarding-actions">
        <button
          type="button"
          className="onboarding-button onboarding-button--back"
          onClick={() => navigate("/onboarding/repository-permissions")}
          disabled={saving}
        >
          <ArrowLeft size={17} aria-hidden="true" />
          Back
        </button>

        <button
          type="button"
          className="onboarding-button onboarding-button--primary"
          disabled={!selectedRepository || loading || saving || !configuration.defaultBranch}
          onClick={handleSaveClick}
        >
          {saving ? (
            <>
              <LoaderCircle size={17} className="configuration-spinner" />
              Saving...
            </>
          ) : (
            <>
              Save & Continue
              <ArrowRight size={17} aria-hidden="true" />
            </>
          )}
        </button>
      </footer>

      <ConfirmDialog
        open={showSaveConfirm}
        title="Save & Finish Setup?"
        message="This is the last step of your configuration. Once saved, DevPilot will start working with your repository."
        confirmLabel="Yes, Save"
        cancelLabel="No, Go Back"
        onConfirm={() => void runSaveFlow()}
        onCancel={() => setShowSaveConfirm(false)}
      />

      <ConfirmDialog
        open={showDialog}
        title="Stop Configuration?"
        message="Do you really want to stop configuration? You'll be signed out and taken back to the login screen."
        confirmLabel="Yes, Stop"
        cancelLabel="No, Continue"
        tone="danger"
        onConfirm={confirmLeave}
        onCancel={cancelLeave}
      />

      <SaveProgressOverlay
        open={saving}
        progress={saveProgress}
        label={saveStatusLabel}
      />
      <RepositoryReadyDialog
        open={showSuccess}
        repositoryName={selectedRepository?.full_name ?? selectedRepository?.name ?? "Repository"}
        branch={configuration.defaultBranch}
        onDashboard={() => navigate("/dashboard", { replace: true })}
        onRepository={() => selectedRepository && navigate(`/repositories/${selectedRepository.id}`, { replace: true })}
      />
    </OnboardingFrame>
  );
}
