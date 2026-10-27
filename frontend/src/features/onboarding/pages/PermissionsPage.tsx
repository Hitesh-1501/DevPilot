import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Check,
  Code2,
  FileCode2,
  GitBranch,
  GitPullRequest,
  LoaderCircle,
  LockKeyhole,
  MessageCircleWarning,
  RefreshCw,
  X,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";

import { OnboardingFrame } from "../components/OnboardingFrame";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { useBrowserBackGuard } from "../hooks/useBrowserBackGuard";
import { ONBOARDING_LEAVE_DIALOG } from "../utils/onboardingExitPolicy";
import { getGitHubLoginUrl } from "../../auth/api/authApi";
import { classifyApiError } from "../../../api/errorMessage";
import {
  getRepositoryPermissions,
  type RepositoryPermissionsResponse,
} from "../api/githubApi";
import { useOnboardingStore } from "../store/onboardingStore";
import "../styles/permissions.css";

type PermissionKey =
  keyof RepositoryPermissionsResponse["permissions"];

const permissionDefinitions: Array<{
  key: PermissionKey;
  icon: typeof FileCode2;
  title: string;
  description: string;
}> = [
  {
    key: "read_repository_code",
    icon: FileCode2,
    title: "Read repository code",
    description: "Access repository files and code.",
  },
  {
    key: "read_issues",
    icon: MessageCircleWarning,
    title: "Read issues",
    description: "View issues and comments.",
  },
  {
    key: "read_pull_requests",
    icon: GitPullRequest,
    title: "Read pull requests",
    description: "View pull requests and changes.",
  },
  {
    key: "read_branches",
    icon: GitBranch,
    title: "Read branches",
    description: "Access branch information.",
  },
  {
    key: "create_draft_pull_requests",
    icon: Code2,
    title: "Publish pull requests",
    description: "Available for separately approved GitHub publication.",
  },
];

const requiredPermissionKeys: PermissionKey[] = [
  "read_repository_code",
  "read_issues",
  "read_pull_requests",
  "read_branches",
];

export default function PermissionsPage() {
  const navigate = useNavigate();
  const { showDialog, confirmLeave, cancelLeave } = useBrowserBackGuard();

  const selectedRepository = useOnboardingStore(
    (state) => state.selectedRepository,
  );
  const setPermissions = useOnboardingStore((state) => state.setPermissions);

  const [permissions, setLocalPermissions] =
    useState<RepositoryPermissionsResponse["permissions"] | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadPermissions = useCallback(async () => {
    if (!selectedRepository) return;

    setLoading(true);
    setError(null);

    try {
      const response = await getRepositoryPermissions(selectedRepository.id);
      setLocalPermissions(response.permissions);
      setPermissions(response.permissions);
    } catch (requestError) {
      setLocalPermissions(null);
      setPermissions(null);
      setError(classifyApiError(requestError, "Unable to check GitHub permissions.").message);
    } finally {
      setLoading(false);
    }
  }, [selectedRepository, setPermissions]);

  useEffect(() => {
    if (!selectedRepository) {
      navigate("/onboarding/repository-access", { replace: true });
      return;
    }

    void loadPermissions();
  }, [loadPermissions, navigate, selectedRepository]);

  const allGranted = useMemo(
    () =>
      Boolean(
        permissions &&
          requiredPermissionKeys.every((key) => permissions[key]),
      ),
    [permissions],
  );

  return (
    <OnboardingFrame currentStep={3} className="permissions-page" currentStatus={error ? "failed" : !loading && !allGranted ? "blocked" : "active"}>
      <header className="onboarding-page-header">
        <h1>Repository Permissions</h1>
        <p>
          DevPilot checks the actual capabilities granted by GitHub for your
          selected repository.
        </p>
      </header>

      <section
        className="permissions-card"
        aria-labelledby="permissions-title"
      >
        <div className="permissions-card__heading">
          <div>
            <h2 id="permissions-title">Required Permissions</h2>
            <p>
              These statuses are checked against the selected repository.
              Pull-request publication remains separately human-approved.
            </p>
          </div>

          {!loading && (
            <button
              type="button"
              className="permissions-refresh"
              onClick={() => void loadPermissions()}
              disabled={loading}
            >
              <RefreshCw size={15} aria-hidden="true" />
              Refresh
            </button>
          )}
        </div>

        <div className="permissions-list">
          {loading && (
            <div className="permission-state" role="status" aria-live="polite">
              <LoaderCircle size={20} className="configuration-spinner" />
              Checking GitHub permissions...
            </div>
          )}

          {!loading &&
            permissionDefinitions.map(
              ({ key, icon: Icon, title, description }) => {
                const granted = permissions?.[key] === true;

                return (
                  <div className="permission-row" key={key}>
                    <span className="permission-icon">
                      <Icon size={20} aria-hidden="true" />
                    </span>

                    <span className="permission-copy">
                      <strong>{title}</strong>
                      <small>{description}</small>
                    </span>

                    <span
                      className={`permission-status ${
                        granted
                          ? "permission-status--granted"
                          : "permission-status--missing"
                      }`}
                    >
                      {granted ? (
                        <>
                          <Check size={15} aria-hidden="true" />
                          Available
                        </>
                      ) : (
                        <>
                          <X size={15} aria-hidden="true" />
                          Unavailable
                        </>
                      )}
                    </span>
                  </div>
                );
              },
            )}
        </div>
      </section>

      {error && (
        <div className="permissions-error" role="alert">
          <AlertCircle size={17} aria-hidden="true" />
          <span>{error}</span>
          <button type="button" onClick={() => void loadPermissions()} disabled={loading}><RefreshCw size={14} aria-hidden="true" /> Retry</button>
        </div>
      )}

      {!loading && !error && !allGranted && (
        <div className="permissions-warning" role="status">
          <LockKeyhole size={16} aria-hidden="true" />
          <span>
            Required read access is unavailable. Reconnect or re-authorize
            GitHub, then refresh this check.
          </span>
          <button
            type="button"
            onClick={() => {
              window.location.assign(getGitHubLoginUrl());
            }}
          >
            Reconnect GitHub
          </button>
        </div>
      )}

      {!loading && !error && allGranted && (
        <div className="permissions-note" role="status" aria-live="polite">
          <LockKeyhole size={16} aria-hidden="true" />
          <span>All required read capabilities are available.</span>
        </div>
      )}

      <footer className="onboarding-actions">
        <button
          type="button"
          className="onboarding-button onboarding-button--back"
          onClick={() => navigate("/onboarding/repository-access")}
          disabled={loading}
        >
          <ArrowLeft size={17} aria-hidden="true" />
          Back
        </button>

        <button
          type="button"
          className="onboarding-button onboarding-button--primary"
          disabled={loading || !allGranted}
          onClick={() => navigate("/onboarding/project-configuration")}
        >
          Continue
          <ArrowRight size={17} aria-hidden="true" />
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
