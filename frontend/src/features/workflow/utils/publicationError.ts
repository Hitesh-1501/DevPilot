import axios from "axios";

import { getApiErrorMessage } from "../../../api/errorMessage";

interface PublicationErrorBody {
  error?: { code?: string; message?: string };
}

const PUBLICATION_MESSAGES: Record<string, string> = {
  PRIVATE_REPOSITORY_SCOPE_REQUIRED: "Reconnect GitHub with private repository access before publishing.",
  GITHUB_REAUTHORIZATION_REQUIRED: "GitHub authorization expired or was revoked. Reconnect the repository before publishing.",
  GITHUB_REPOSITORY_UNAVAILABLE: "Current GitHub access is unavailable. Reconnect and synchronize the repository before publishing.",
  GITHUB_REPOSITORY_WRITE_DENIED: "GitHub does not currently allow publication to this repository. Verify write access and organization policy.",
  GITHUB_PROTECTED_BRANCH: "The selected publication branch is protected and cannot be updated by DevPilot.",
  GITHUB_RATE_LIMITED: "GitHub rate limiting prevented publication. Retry after the provider window resets.",
  GITHUB_PUBLICATION_CONNECTION_UNAVAILABLE: "GitHub could not be reached. Check the saved publication state before retrying.",
  PUBLICATION_SOURCE_CHANGED: "The pinned source revision changed. Generate and approve a new workflow before publishing.",
  PUBLICATION_BRANCH_MISMATCH: "The saved publication branch no longer matches the verified commit. Reconcile the remote state before continuing.",
};

export function getPublicationErrorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError<PublicationErrorBody>(error)) {
    const code = error.response?.data?.error?.code;
    if (code && PUBLICATION_MESSAGES[code]) return PUBLICATION_MESSAGES[code];
  }
  return getApiErrorMessage(error, fallback);
}

export function getSavedPublicationRecovery(code: string | null | undefined): string | null {
  return code ? PUBLICATION_MESSAGES[code] ?? null : null;
}
