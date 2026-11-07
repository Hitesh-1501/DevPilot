const DEFAULT_PROBE_URLS = [
  "https://www.gstatic.com/generate_204",
  "https://1.1.1.1/cdn-cgi/trace",
] as const;

const DEFAULT_PROBE_TIMEOUT_MS = 3_000;

export interface ConnectivityProbeOptions {
  browserOnline?: boolean;
  fetcher?: typeof fetch;
  signal?: AbortSignal;
  timeoutMs?: number;
  urls?: readonly string[];
}

/**
 * Checks internet reachability independently of the DevPilot API.
 *
 * `navigator.onLine` is only a network-adapter hint on several browsers. A
 * laptop can remain "online" while Wi-Fi has no internet route. The fallback
 * endpoint is attempted only when the first probe fails, reducing both noise
 * and the chance that one blocked connectivity endpoint creates a false alarm.
 */
export async function probeInternetReachability({
  browserOnline = true,
  fetcher = fetch,
  signal,
  timeoutMs = DEFAULT_PROBE_TIMEOUT_MS,
  urls = DEFAULT_PROBE_URLS,
}: ConnectivityProbeOptions = {}): Promise<boolean> {
  if (!browserOnline || signal?.aborted) return false;

  for (const url of urls) {
    const controller = new AbortController();
    const abortProbe = () => controller.abort();
    signal?.addEventListener("abort", abortProbe, { once: true });
    const timeout = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const response = await fetcher(url, {
        cache: "no-store",
        credentials: "omit",
        method: "GET",
        mode: "no-cors",
        redirect: "follow",
        signal: controller.signal,
      });
      // Cross-origin no-cors probes are opaque. Same-origin/configured probes
      // retain their real status and must not turn a 404/5xx into "online".
      if (response.type !== "opaque" && !response.ok) continue;
      return true;
    } catch {
      if (signal?.aborted) return false;
    } finally {
      clearTimeout(timeout);
      signal?.removeEventListener("abort", abortProbe);
    }
  }

  return false;
}

