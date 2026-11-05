export type ReportsSortKey = "started" | "updated" | "status" | "issue";
export type ReportsSortDirection = "asc" | "desc";

export interface ReportsUrlState {
  status: string;
  repositoryId: string;
  dateFrom: string;
  dateTo: string;
  search: string;
  sortBy: ReportsSortKey;
  sortDirection: ReportsSortDirection;
  page: number;
}

export const DEFAULT_REPORTS_URL_STATE: ReportsUrlState = {
  status: "",
  repositoryId: "",
  dateFrom: "",
  dateTo: "",
  search: "",
  sortBy: "started",
  sortDirection: "desc",
  page: 1,
};

const REPORT_STATUSES = new Set([
  "pending", "running", "ready_for_execution", "coding_complete", "validation_failed",
  "awaiting_publication", "failed", "completed", "cancelled",
]);
const SORT_KEYS = new Set<ReportsSortKey>(["started", "updated", "status", "issue"]);
const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

function validDate(value: string | null): string {
  if (!value || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return "";
  const [year, month, day] = value.split("-").map(Number);
  const date = new Date(Date.UTC(year, month - 1, day));
  return date.getUTCFullYear() === year
    && date.getUTCMonth() === month - 1
    && date.getUTCDate() === day ? value : "";
}

export function parseReportsUrlState(params: URLSearchParams): ReportsUrlState {
  const statusValue = params.get("status") ?? "";
  const repositoryValue = params.get("repository") ?? "";
  let dateFrom = validDate(params.get("from"));
  let dateTo = validDate(params.get("to"));
  if (dateFrom && dateTo && dateFrom > dateTo) {
    dateFrom = "";
    dateTo = "";
  }
  const searchValue = (params.get("q") ?? "").trim();
  const sortValue = params.get("sort") as ReportsSortKey | null;
  const directionValue = params.get("direction");
  const pageValue = Number(params.get("page"));

  return {
    status: REPORT_STATUSES.has(statusValue) ? statusValue : "",
    repositoryId: UUID_PATTERN.test(repositoryValue) ? repositoryValue : "",
    dateFrom,
    dateTo,
    search: searchValue.length <= 120 ? searchValue : "",
    sortBy: sortValue && SORT_KEYS.has(sortValue) ? sortValue : "started",
    sortDirection: directionValue === "asc" ? "asc" : "desc",
    page: Number.isSafeInteger(pageValue) && pageValue >= 1 ? pageValue : 1,
  };
}

export function serializeReportsUrlState(state: ReportsUrlState): URLSearchParams {
  const params = new URLSearchParams();
  if (state.status) params.set("status", state.status);
  if (state.repositoryId) params.set("repository", state.repositoryId);
  if (state.dateFrom) params.set("from", state.dateFrom);
  if (state.dateTo) params.set("to", state.dateTo);
  if (state.search) params.set("q", state.search);
  if (state.sortBy !== "started") params.set("sort", state.sortBy);
  if (state.sortDirection !== "desc") params.set("direction", state.sortDirection);
  if (state.page > 1) params.set("page", String(state.page));
  return params;
}

export function updateReportsUrlState(
  state: ReportsUrlState,
  patch: Partial<ReportsUrlState>,
  resetPage = false,
): URLSearchParams {
  return serializeReportsUrlState({ ...state, ...patch, page: resetPage ? 1 : patch.page ?? state.page });
}

export function nextReportsSort(
  state: Pick<ReportsUrlState, "sortBy" | "sortDirection">,
  key: ReportsSortKey,
): Pick<ReportsUrlState, "sortBy" | "sortDirection"> {
  return {
    sortBy: key,
    sortDirection: state.sortBy === key && state.sortDirection === "asc" ? "desc" : "asc",
  };
}

export function reportsAriaSort(
  key: ReportsSortKey,
  state: Pick<ReportsUrlState, "sortBy" | "sortDirection">,
): "ascending" | "descending" | undefined {
  if (state.sortBy !== key) return undefined;
  return state.sortDirection === "asc" ? "ascending" : "descending";
}

export function reportsSortActionLabel(
  label: string,
  key: ReportsSortKey,
  state: Pick<ReportsUrlState, "sortBy" | "sortDirection">,
): string {
  const next = nextReportsSort(state, key);
  return `Sort by ${label}, ${next.sortDirection === "asc" ? "ascending" : "descending"}`;
}
