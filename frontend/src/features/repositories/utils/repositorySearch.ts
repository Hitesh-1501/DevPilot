export const MINIMUM_REPOSITORY_SUGGESTION_CHARACTERS = 2;

export function shouldLoadRepositorySuggestions(query: string): boolean {
  return query.trim().length >= MINIMUM_REPOSITORY_SUGGESTION_CHARACTERS;
}

export function nextRepositorySuggestionIndex(
  current: number,
  key: "ArrowDown" | "ArrowUp",
  count: number,
): number {
  if (count <= 0) return -1;
  if (key === "ArrowDown") return current < count - 1 ? current + 1 : 0;
  return current > 0 ? current - 1 : count - 1;
}
