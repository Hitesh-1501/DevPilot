import { create } from "zustand";
import { getCurrentUser, type CurrentUser } from "../api/profileApi";

interface ProfileState {
  profile: CurrentUser | null;
  status: "idle" | "loading" | "ready" | "error";

  setProfile: (profile: CurrentUser) => void;
  /** Loads the signed-in user once; no-op if already loaded/loading. */
  ensureProfile: () => Promise<void>;
  clearProfile: () => void;
}

// Deliberately NOT persisted: the profile always comes from the
// server for whoever is signed in right now, so switching GitHub
// accounts in the same browser can never show the previous user.
export const useProfileStore = create<ProfileState>()((set, get) => ({
  profile: null,
  status: "idle",

  setProfile: (profile) => set({ profile, status: "ready" }),

  ensureProfile: async () => {
    const { status } = get();

    if (status === "loading" || status === "ready") return;

    set({ status: "loading" });

    try {
      const profile = await getCurrentUser();
      set({ profile, status: "ready" });
    } catch {
      set({ status: "error" });
    }
  },

  clearProfile: () => set({ profile: null, status: "idle" }),
}));
