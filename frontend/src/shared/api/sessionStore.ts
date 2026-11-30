export const SESSION_STORAGE_KEY = 'banklytics.auth.session';
const SESSION_CHANGED_EVENT = 'banklytics:session-changed';

export interface StoredSession<TUser = unknown> {
  user: TUser;
  accessToken: string;
  refreshToken: string;
  expiresAt: string;
}

export function readStoredSession<TUser = unknown>(): StoredSession<TUser> | null {
  const rawSession = window.sessionStorage.getItem(SESSION_STORAGE_KEY);
  if (!rawSession) return null;

  try {
    return JSON.parse(rawSession) as StoredSession<TUser>;
  } catch {
    window.sessionStorage.removeItem(SESSION_STORAGE_KEY);
    return null;
  }
}

export function writeStoredSession<TUser>(session: StoredSession<TUser>) {
  window.sessionStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(session));
  window.dispatchEvent(new CustomEvent(SESSION_CHANGED_EVENT));
}

export function clearStoredSession() {
  window.sessionStorage.removeItem(SESSION_STORAGE_KEY);
  window.dispatchEvent(new CustomEvent(SESSION_CHANGED_EVENT));
}

export function subscribeToSession(listener: () => void) {
  window.addEventListener(SESSION_CHANGED_EVENT, listener);
  window.addEventListener('storage', listener);
  return () => {
    window.removeEventListener(SESSION_CHANGED_EVENT, listener);
    window.removeEventListener('storage', listener);
  };
}
