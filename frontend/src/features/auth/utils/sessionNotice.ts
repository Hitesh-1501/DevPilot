export const SESSION_NOTICE_KEY = "devpilot-session-notice";
export const SESSION_EXPIRED_MESSAGE = "Your session expired. Please sign in again.";

interface NoticeStorage {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
}

export function rememberSessionExpired(storage: NoticeStorage = window.sessionStorage): void {
  try { storage.setItem(SESSION_NOTICE_KEY, SESSION_EXPIRED_MESSAGE); } catch { /* Redirect still proceeds when browser storage is unavailable. */ }
}

export function consumeSessionNotice(storage: NoticeStorage = window.sessionStorage): string | null {
  try {
    const message = storage.getItem(SESSION_NOTICE_KEY);
    storage.removeItem(SESSION_NOTICE_KEY);
    return message === SESSION_EXPIRED_MESSAGE ? message : null;
  } catch {
    return null;
  }
}
