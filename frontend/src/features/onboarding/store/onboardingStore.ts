import { create } from "zustand";
import { persist } from "zustand/middleware";
import type {
  GitHubRepository,
  RepositoryPermissionsResponse,
} from "../api/githubApi";

export interface ProjectConfiguration {
  defaultBranch: string;
  aiAnalysis: boolean;
  automaticIssueAnalysis: boolean;
  draftPullRequests: boolean;
  workflowNotifications: boolean;
}

interface OnboardingState {
  selectedRepository: GitHubRepository | null;
  permissions: RepositoryPermissionsResponse["permissions"] | null;
  configuration: ProjectConfiguration;
  permissionsChecked: boolean;
  configurationSaved: boolean;
  onboardingCompleted: boolean;

  setSelectedRepository: (repository: GitHubRepository | null) => void;
  setPermissions: (
    permissions: RepositoryPermissionsResponse["permissions"] | null,
  ) => void;
  setConfiguration: (configuration: Partial<ProjectConfiguration>) => void;
  setPermissionsChecked: (value: boolean) => void;
  setConfigurationSaved: (value: boolean) => void;
  setOnboardingCompleted: (value: boolean) => void;
  resetOnboarding: () => void;
}

const initialConfiguration: ProjectConfiguration = {
  defaultBranch: "",
  // Compatibility fields remain in the API/database contract, but the
  // application does not currently enforce these as runtime preferences.
  // New repository configurations therefore use fail-safe values and the
  // onboarding UI does not expose misleading switches for them.
  aiAnalysis: false,
  automaticIssueAnalysis: false,
  draftPullRequests: false,
  workflowNotifications: true,
};

export const useOnboardingStore = create<OnboardingState>()(
  persist(
    (set) => ({
      selectedRepository: null,
      permissions: null,
      configuration: initialConfiguration,
      permissionsChecked: false,
      configurationSaved: false,
      onboardingCompleted: false,

      setSelectedRepository: (repository) =>
        set({
          selectedRepository: repository,
          permissions: null,
          permissionsChecked: false,
          configurationSaved: false,
          onboardingCompleted: false,
          configuration: {
            ...initialConfiguration,
            defaultBranch: repository?.default_branch ?? "",
          },
        }),

      setPermissions: (permissions) =>
        set({
          permissions,
          permissionsChecked: permissions !== null,
        }),

      setConfiguration: (configuration) =>
        set((state) => ({
          configuration: { ...state.configuration, ...configuration },
          configurationSaved: false,
          onboardingCompleted: false,
        })),

      setPermissionsChecked: (value) => set({ permissionsChecked: value }),
      setConfigurationSaved: (value) => set({ configurationSaved: value }),
      setOnboardingCompleted: (value) =>
        set({ onboardingCompleted: value }),

      resetOnboarding: () =>
        set({
          selectedRepository: null,
          permissions: null,
          configuration: initialConfiguration,
          permissionsChecked: false,
          configurationSaved: false,
          onboardingCompleted: false,
        }),
    }),
    { name: "devpilot-onboarding" },
  ),
);
