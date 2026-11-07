import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type PropsWithChildren,
} from "react";
import { LoaderCircle, LogIn, RefreshCw, ServerCrash, ShieldAlert, WifiOff } from "lucide-react";

import { classifyApiError } from "../../../api/errorMessage";
import { queryClient } from "../../../app/queryClient";
import { getCurrentUser } from "../api/profileApi";
import { useAuthStore } from "../store/authStore";
import { useProfileStore } from "../store/profileStore";
import { useOnboardingStore } from "../../onboarding/store/onboardingStore";
import {
  CONNECTION_RESTORED_EVENT,
  connectivityPhaseForFailure,
  initialConnectivityPhase,
  type ConnectivityPhase,
} from "../utils/connectivityState";
import { probeInternetReachability } from "../utils/connectivityProbe";
import "../styles/connectivity.css";

const CONNECTIVITY_HEARTBEAT_MS = 10_000;
const CONFIGURED_PROBE_URLS = (import.meta.env.VITE_CONNECTIVITY_PROBE_URLS as string | undefined)
  ?.split(",")
  .map((url) => url.trim())
  .filter(Boolean);

function browserIsOnline(): boolean {
  return typeof navigator === "undefined" || navigator.onLine;
}

function ConnectivityState({
  phase,
  message,
  onRetry,
  onSignIn,
}: {
  phase: Exclude<ConnectivityPhase, "online">;
  message: string | null;
  onRetry: () => void;
  onSignIn: () => void;
}) {
  const working = phase === "checking" || phase === "reconnecting";
  const offline = phase === "offline";
  const accessDenied = phase === "access-denied";
  const title = phase === "checking"
    ? "Connecting to DevPilot"
    : phase === "reconnecting"
      ? "Reconnecting securely"
      : offline
        ? "No internet connection"
        : accessDenied
          ? "Session access required"
          : "DevPilot backend unavailable";
  const description = phase === "checking"
    ? "Validating your saved session before loading account data."
    : phase === "reconnecting"
      ? "Your connection returned. DevPilot is revalidating the current session and refreshing saved data."
      : offline
        ? "Reconnect to the internet to continue. Your DevPilot session has not been signed out."
        : accessDenied
          ? message ?? "Your session expired or no longer has permission to access this account. Please sign in again."
          : message ?? "The browser is online, but the DevPilot service could not be reached.";
  const Icon = working ? LoaderCircle : offline ? WifiOff : accessDenied ? ShieldAlert : ServerCrash;

  return <section
    className={`connectivity-state connectivity-state--${phase}`}
    role={working ? "status" : "alert"}
    aria-live={working ? "polite" : "assertive"}
    aria-busy={working}
    tabIndex={-1}
  >
    <div className="connectivity-state__card">
      <div className="connectivity-state__visual" aria-hidden="true">
        <i className="connectivity-state__orbit connectivity-state__orbit--outer" />
        <i className="connectivity-state__orbit connectivity-state__orbit--inner" />
        <i className="connectivity-state__node connectivity-state__node--one" />
        <i className="connectivity-state__node connectivity-state__node--two" />
        <i className="connectivity-state__node connectivity-state__node--three" />
        <span className="connectivity-state__icon"><Icon className={working ? "is-spinning" : undefined} /></span>
      </div>
      <span className="connectivity-state__eyebrow">Network &amp; session safety</span>
      <h1>{title}</h1>
      <p>{description}</p>
      {!working && (accessDenied
        ? <button type="button" onClick={onSignIn}><LogIn size={17} aria-hidden="true" /> Sign in again</button>
        : <button type="button" onClick={onRetry} disabled={offline && !browserIsOnline()}>
          <RefreshCw size={17} aria-hidden="true" /> Retry connection
        </button>)}
      <small>{offline ? "DevPilot will detect reconnection automatically." : "No workflow or publication action is retried automatically."}</small>
    </div>
  </section>;
}

export function ProtectedConnectivityGate({ children }: PropsWithChildren) {
  const profileStatus = useProfileStore((state) => state.status);
  const setProfile = useProfileStore((state) => state.setProfile);
  const [phase, setPhase] = useState<ConnectivityPhase>(() =>
    initialConnectivityPhase(browserIsOnline(), profileStatus === "ready"));
  const [message, setMessage] = useState<string | null>(null);
  const [hasConnected, setHasConnected] = useState(profileStatus === "ready");
  const requestId = useRef(0);
  const validationPromise = useRef<Promise<void> | null>(null);
  const probeController = useRef<AbortController | null>(null);
  const mounted = useRef(true);
  const phaseRef = useRef(phase);
  const contentRef = useRef<HTMLDivElement>(null);
  const stateRef = useRef<HTMLElement>(null);

  const returnToSignIn = useCallback(() => {
    queryClient.clear();
    useProfileStore.getState().clearProfile();
    useOnboardingStore.getState().resetOnboarding();
    useAuthStore.getState().clearAuth();
    window.location.assign("/login?reason=session-expired");
  }, []);

  useEffect(() => { phaseRef.current = phase; }, [phase]);

  const validateConnection = useCallback((recovery: boolean, silent = false) => {
    if (!browserIsOnline()) {
      requestId.current += 1;
      probeController.current?.abort();
      validationPromise.current = null;
      setPhase("offline");
      setMessage(null);
      return Promise.resolve();
    }
    if (validationPromise.current) return validationPromise.current;

    const context = ++requestId.current;
    const sessionVersion = useAuthStore.getState().sessionVersion;
    const controller = new AbortController();
    probeController.current?.abort();
    probeController.current = controller;
    if (!silent) {
      setPhase(recovery ? "reconnecting" : "checking");
      setMessage(null);
    }

    const validation = probeInternetReachability({
      browserOnline: browserIsOnline(),
      signal: controller.signal,
      urls: CONFIGURED_PROBE_URLS?.length ? CONFIGURED_PROBE_URLS : undefined,
    })
      .then(async (internetReachable) => {
        if (!mounted.current || context !== requestId.current) return null;
        if (!internetReachable) {
          setPhase("offline");
          setMessage(null);
          return null;
        }
        return getCurrentUser();
      })
      .then(async (profile) => {
        if (!profile) return;
        if (!mounted.current || context !== requestId.current) return;
        const auth = useAuthStore.getState();
        if (!auth.isAuthenticated || auth.sessionVersion !== sessionVersion) return;
        if (!browserIsOnline()) {
          setPhase("offline");
          return;
        }

        setProfile(profile);
        if (recovery) {
          await queryClient.invalidateQueries({ refetchType: "active" });
          if (!mounted.current || context !== requestId.current) return;
          window.dispatchEvent(new Event(CONNECTION_RESTORED_EVENT));
        }
        setHasConnected(true);
        setPhase("online");
      })
      .catch((error: unknown) => {
        if (!mounted.current || context !== requestId.current) return;
        const classification = classifyApiError(error, "DevPilot could not validate the current session.");
        setPhase(connectivityPhaseForFailure(classification.kind, browserIsOnline()));
        setMessage(classification.message);
      })
      .finally(() => {
        if (context === requestId.current) {
          validationPromise.current = null;
          if (probeController.current === controller) probeController.current = null;
        }
      });
    validationPromise.current = validation;
    return validation;
  }, [setProfile]);

  useEffect(() => {
    mounted.current = true;
    void validateConnection(false);

    const handleOffline = () => {
      requestId.current += 1;
      probeController.current?.abort();
      validationPromise.current = null;
      setPhase("offline");
      setMessage(null);
    };
    const handleOnline = () => { void validateConnection(true); };
    const validateVisibleConnection = () => {
      if (document.visibilityState === "visible") {
        void validateConnection(phaseRef.current !== "online", phaseRef.current === "online");
      }
    };
    window.addEventListener("offline", handleOffline);
    window.addEventListener("online", handleOnline);
    window.addEventListener("focus", validateVisibleConnection);
    document.addEventListener("visibilitychange", validateVisibleConnection);
    const heartbeat = window.setInterval(
      () => void validateConnection(phaseRef.current !== "online", phaseRef.current === "online"),
      CONNECTIVITY_HEARTBEAT_MS,
    );
    return () => {
      mounted.current = false;
      requestId.current += 1;
      probeController.current?.abort();
      validationPromise.current = null;
      window.removeEventListener("offline", handleOffline);
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("focus", validateVisibleConnection);
      document.removeEventListener("visibilitychange", validateVisibleConnection);
      window.clearInterval(heartbeat);
    };
    // The gate intentionally validates once per protected-shell mount. Later
    // validation is driven by browser connectivity events or explicit Retry.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [validateConnection]);

  const blocked = phase !== "online";
  useEffect(() => {
    const content = contentRef.current;
    if (!content) return;
    if (blocked) content.setAttribute("inert", "");
    else content.removeAttribute("inert");
  }, [blocked]);

  useEffect(() => {
    if (blocked) stateRef.current?.focus();
  }, [blocked, phase]);

  if (!hasConnected && blocked) {
    return <div ref={(node) => { stateRef.current = node?.querySelector<HTMLElement>("section") ?? null; }}>
      <ConnectivityState phase={phase} message={message} onRetry={() => void validateConnection(true)} onSignIn={returnToSignIn} />
    </div>;
  }

  return <div className="protected-connectivity">
    <div ref={contentRef} className="protected-connectivity__content">{children}</div>
    {blocked && <div ref={(node) => { stateRef.current = node?.querySelector<HTMLElement>("section") ?? null; }} className="protected-connectivity__overlay">
      <ConnectivityState phase={phase} message={message} onRetry={() => void validateConnection(true)} onSignIn={returnToSignIn} />
    </div>}
  </div>;
}
