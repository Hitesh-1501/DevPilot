import type { SettingsData } from "../api/applicationApi";

export type SettingsProvider = "gemini" | "openai";

export interface ProviderSelectionState {
  selected: "gemini";
  feedback: string | null;
}

export const OPENAI_COMING_SOON_MESSAGE = "OpenAI integration is coming soon.";

export const initialProviderSelectionState: ProviderSelectionState = {
  selected: "gemini",
  feedback: null,
};

export function activateSettingsProvider(
  state: ProviderSelectionState,
  provider: SettingsProvider,
): ProviderSelectionState {
  if (provider === "gemini") return state;
  return { selected: "gemini", feedback: OPENAI_COMING_SOON_MESSAGE };
}

export function dismissProviderFeedback(state: ProviderSelectionState): ProviderSelectionState {
  return state.feedback ? { ...state, feedback: null } : state;
}

export function filterSettingsRepositories(
  repositories: SettingsData["repositories"],
  query: string,
) {
  const normalizedQuery = query.trim().toLocaleLowerCase();
  if (!normalizedQuery) return repositories;
  return repositories.filter((repository) =>
    [repository.full_name, repository.configured_branch, repository.default_branch]
      .filter(Boolean)
      .some((value) => value!.toLocaleLowerCase().includes(normalizedQuery)),
  );
}

export function groupSettingsRepositories(
  repositories: SettingsData["repositories"],
  query = "",
) {
  const filtered = filterSettingsRepositories(repositories, query);
  return {
    configured: filtered.filter((repository) => Boolean(repository.configured_branch)),
    other: filtered.filter((repository) => !repository.configured_branch),
  };
}

export function getSettingsInitials(...values: Array<string | null | undefined>) {
  const value = values.find((candidate) => candidate?.trim())?.trim();
  if (!value) return "?";
  const segments = value.split(/[\s@._-]+/).filter(Boolean);
  return segments.slice(0, 2).map((segment) => segment[0]).join("").toUpperCase();
}

export function getRepositorySettingsPath(repositoryId: string) {
  return `/repositories/${encodeURIComponent(repositoryId)}/settings`;
}
