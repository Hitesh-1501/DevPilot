import type { ApiErrorKind } from "../../../api/errorMessage";

export const CONNECTION_RESTORED_EVENT = "devpilot:connection-restored";

export type ConnectivityPhase =
  | "checking"
  | "online"
  | "offline"
  | "reconnecting"
  | "backend-unavailable"
  | "access-denied";

export function initialConnectivityPhase(
  online: boolean,
  profileReady: boolean,
): ConnectivityPhase {
  if (!online) return "offline";
  return profileReady ? "online" : "checking";
}

export function connectivityPhaseForFailure(
  kind: ApiErrorKind,
  online: boolean,
): Exclude<ConnectivityPhase, "checking" | "online" | "reconnecting"> {
  if (!online || kind === "offline") return "offline";
  if (kind === "unauthorized" || kind === "forbidden") return "access-denied";
  return "backend-unavailable";
}
