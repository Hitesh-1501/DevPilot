import { useOnboardingStore } from "../../onboarding/store/onboardingStore";
import { clearServerState } from "../../../app/queryClient";
import { revokeSession } from "../api/profileApi";
import { useAuthStore } from "../store/authStore";
import { useProfileStore } from "../store/profileStore";

/**
 * Signs the current user out completely.
 *
 * - revokes the refresh-token session on the server (best effort, so a
 *   network failure never traps someone in a signed-in state)
 * - clears the persisted onboarding state, which is stored per browser,
 *   so the next person to sign in on this machine doesn't inherit the
 *   previous user's selected repository and configuration
 * - clears the cached profile and credentials
 *
 * Navigation is left to the caller / ProtectedRoute.
 */
export function signOut(): void {
  const { refreshToken } = useAuthStore.getState();

  if (refreshToken) {
    void revokeSession(refreshToken).catch(() => {
      // Ignored: the local sign-out below still happens, and the
      // server-side session simply expires on its own.
    });
  }

  useOnboardingStore.getState().resetOnboarding();
  useProfileStore.getState().clearProfile();
  clearServerState();
  useAuthStore.getState().signOut();
}
