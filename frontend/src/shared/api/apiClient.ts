import { env } from '../../config/env';
import {
  clearStoredSession,
  readStoredSession,
  writeStoredSession,
} from './sessionStore';

export interface ApiEnvelope<T> {
  data: T | null;
  meta: Record<string, unknown>;
  error: {
    code: string;
    message: string;
    details?: unknown[];
  } | null;
}

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly code = 'REQUEST_FAILED',
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

interface RequestOptions extends Omit<RequestInit, 'body'> {
  body?: unknown;
  accessToken?: string;
  authenticated?: boolean;
}

export interface ApiResult<T> {
  data: T;
  meta: Record<string, unknown>;
}

export interface DownloadResult {
  blob: Blob;
  filename: string;
}

interface RefreshPayload {
  access_token: string;
  refresh_token: string;
  expires_in: number;
}

let refreshRequest: Promise<string | null> | null = null;

async function refreshAccessToken(): Promise<string | null> {
  const session = readStoredSession();
  if (!session?.refreshToken) return null;

  const response = await fetch(`${env.apiBaseUrl}/auth/refresh`, {
    method: 'POST',
    headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: session.refreshToken }),
  });
  const payload = (await response.json()) as ApiEnvelope<RefreshPayload>;
  if (!response.ok || !payload.data || payload.error) {
    clearStoredSession();
    return null;
  }
  writeStoredSession({
    ...session,
    accessToken: payload.data.access_token,
    refreshToken: payload.data.refresh_token,
    expiresAt: new Date(Date.now() + payload.data.expires_in * 1000).toISOString(),
  });
  return payload.data.access_token;
}

async function getRefreshedAccessToken() {
  refreshRequest ??= refreshAccessToken().finally(() => {
    refreshRequest = null;
  });
  return refreshRequest;
}

async function executeRequest<T>(
  path: string,
  options: RequestOptions,
  token: string | undefined,
): Promise<{ response: Response; payload: ApiEnvelope<T> }> {
  const { body } = options;
  const requestOptions = { ...options };
  delete requestOptions.body;
  delete requestOptions.authenticated;
  delete requestOptions.accessToken;
  const headers = new Headers(requestOptions.headers);
  headers.set('Accept', 'application/json');
  const isFormData = body instanceof FormData;
  if (body !== undefined && !isFormData) headers.set('Content-Type', 'application/json');
  if (token) headers.set('Authorization', `Bearer ${token}`);

  const response = await fetch(`${env.apiBaseUrl}${path}`, {
    ...requestOptions,
    headers,
    body: body === undefined ? undefined : isFormData ? body : JSON.stringify(body),
  });
  let payload: ApiEnvelope<T>;
  try {
    payload = (await response.json()) as ApiEnvelope<T>;
  } catch {
    payload = {
      data: null,
      meta: {},
      error: { code: 'INVALID_RESPONSE', message: 'The server returned an invalid response.' },
    };
  }
  return { response, payload };
}

export async function apiRequestWithMeta<T>(
  path: string,
  options: RequestOptions = {},
): Promise<ApiResult<T>> {
  const authenticated = options.authenticated ?? true;
  const initialToken =
    options.accessToken ?? (authenticated ? readStoredSession()?.accessToken : undefined);
  let result = await executeRequest<T>(path, options, initialToken);

  if (result.response.status === 401 && authenticated && !path.startsWith('/auth/')) {
    const refreshedToken = await getRefreshedAccessToken();
    if (refreshedToken) result = await executeRequest<T>(path, options, refreshedToken);
  }

  const { response, payload } = result;
  if (!response.ok || payload.error) {
    throw new ApiError(
      payload.error?.message ?? 'The request could not be completed.',
      response.status,
      payload.error?.code,
    );
  }
  if (payload.data === null) {
    throw new ApiError('The API returned an empty response.', response.status, 'EMPTY_RESPONSE');
  }
  return { data: payload.data, meta: payload.meta };
}

export async function apiRequest<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  return (await apiRequestWithMeta<T>(path, options)).data;
}

async function downloadResponse(path: string, token: string | undefined) {
  return fetch(`${env.apiBaseUrl}${path}`, {
    headers: {
      Accept: 'application/octet-stream',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });
}

export async function apiDownload(path: string): Promise<DownloadResult> {
  let response = await downloadResponse(path, readStoredSession()?.accessToken);
  if (response.status === 401) {
    const refreshedToken = await getRefreshedAccessToken();
    if (refreshedToken) response = await downloadResponse(path, refreshedToken);
  }
  if (!response.ok) {
    let message = 'The report could not be downloaded.';
    try {
      const payload = (await response.json()) as ApiEnvelope<unknown>;
      message = payload.error?.message ?? message;
    } catch {
      // The fallback message covers non-JSON proxy and server failures.
    }
    throw new ApiError(message, response.status, 'DOWNLOAD_FAILED');
  }
  const disposition = response.headers.get('Content-Disposition') ?? '';
  const filename = disposition.match(/filename="?([^";]+)"?/i)?.[1] ?? 'aapdc-report';
  return { blob: await response.blob(), filename };
}
