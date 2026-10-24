import { getApiErrorMessage } from "../../../api/errorMessage";

export function aiError(error: unknown, fallback: string): string {
  return getApiErrorMessage(error, fallback);
}
