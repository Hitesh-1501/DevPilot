import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { AuthTokenResponse } from "../api/authApi";

interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  tokenType: string | null;
  expiresIn: number | null;
  isAuthenticated: boolean;

  /**
   * True only right after the user deliberately chose "Log Out" (not
   * persisted). Lets ProtectedRoute send an intentional logout to the
   * landing page, while an expired/invalid session still goes to the
   * login screen.
   */
  signedOut: boolean;

  setTokens: (tokens: AuthTokenResponse) => void;
  /** Clear credentials because the session is no longer valid. */
  clearAuth: () => void;
  /** Clear credentials because the user chose to log out. */
  signOut: () => void;
  /** The signed-out landing page has taken over; forget the flag. */
  acknowledgeSignOut: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      accessToken: null,
      refreshToken: null,
      tokenType: null,
      expiresIn: null,
      isAuthenticated: false,
      signedOut: false,

      setTokens: (tokens) =>
        set({
          accessToken: tokens.access_token,
          refreshToken: tokens.refresh_token,
          tokenType: tokens.token_type,
          expiresIn: tokens.expires_in,
          isAuthenticated: true,
          signedOut: false,
        }),

      clearAuth: () =>
        set({
          accessToken: null,
          refreshToken: null,
          tokenType: null,
          expiresIn: null,
          isAuthenticated: false,
        }),

      signOut: () =>
        set({
          accessToken: null,
          refreshToken: null,
          tokenType: null,
          expiresIn: null,
          isAuthenticated: false,
          signedOut: true,
        }),

      acknowledgeSignOut: () => set({ signedOut: false }),
    }),
    {
      name: "devpilot-auth",
      partialize: (state) => ({
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        tokenType: state.tokenType,
        expiresIn: state.expiresIn,
        isAuthenticated: state.isAuthenticated,
      }),
    },
  ),
);
