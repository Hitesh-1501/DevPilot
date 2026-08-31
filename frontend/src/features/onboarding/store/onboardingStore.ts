import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { GitHubRepository } from "../api/githubApi";

interface ProjectConfiguration {
  defaultBranch: string;
  aiAnalysis: boolean;
  automaticIssueAnalysis: boolean;
  draftPullRequests: boolean;
}

interface OnboardingState {
  selectedRepository: GitHubRepository | null;
  configuration: ProjectConfiguration;
  setSelectedRepository: (repository: GitHubRepository | null) => void;
  setConfiguration: (configuration: Partial<ProjectConfiguration>) => void;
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

      setSelectedRepository: (repository) =>
        set((state) => ({
          selectedRepository: repository,
          configuration: {
            ...state.configuration,
            defaultBranch: repository?.default_branch ?? "",
          },
        })),

      setConfiguration: (configuration) =>
        set((state) => ({
          configuration: { ...state.configuration, ...configuration },
        })),

      resetOnboarding: () =>
        set({
          selectedRepository: null,
          configuration: initialConfiguration,
        }),
    }),
    { name: "devpilot-onboarding" },
  ),
);
