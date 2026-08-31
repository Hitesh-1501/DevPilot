import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { GitHubRepository } from "../api/githubApi";

export interface ProjectConfiguration {
  defaultBranch: string;
  aiAnalysis: boolean;
  automaticIssueAnalysis: boolean;
  draftPullRequests: boolean;
}

interface OnboardingState {
  selectedRepository: GitHubRepository | null;
  configuration: ProjectConfiguration;
  permissionsChecked: boolean;
  configurationSaved: boolean;
  setSelectedRepository: (repository: GitHubRepository | null) => void;
  setConfiguration: (configuration: Partial<ProjectConfiguration>) => void;
  setPermissionsChecked: (value: boolean) => void;
  setConfigurationSaved: (value: boolean) => void;
  resetOnboarding: () => void;
}

const initialConfiguration: ProjectConfiguration = {
  defaultBranch: "",
  aiAnalysis: true,
  automaticIssueAnalysis: true,
  draftPullRequests: true,
};

export const useOnboardingStore = create<OnboardingState>()(
  persist(
    (set) => ({
      selectedRepository: null,
      configuration: initialConfiguration,
      permissionsChecked: false,
      configurationSaved: false,

      setSelectedRepository: (repository) =>
        set({
          selectedRepository: repository,
          permissionsChecked: false,
          configurationSaved: false,
          configuration: {
            ...initialConfiguration,
            defaultBranch: repository?.default_branch ?? "",
          },
        }),

      setConfiguration: (configuration) =>
        set((state) => ({
          configuration: { ...state.configuration, ...configuration },
          configurationSaved: false,
        })),

      setPermissionsChecked: (value) => set({ permissionsChecked: value }),
      setConfigurationSaved: (value) => set({ configurationSaved: value }),

      resetOnboarding: () =>
        set({
          selectedRepository: null,
          configuration: initialConfiguration,
          permissionsChecked: false,
          configurationSaved: false,
        }),
    }),
    { name: "devpilot-onboarding" },
  ),
);
