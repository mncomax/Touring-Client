/**
 * Minimaler API-Client-Stub.
 *
 * Auth-Header-Befüllung ist Placeholder bis Wave 2a (Supabase-Session-Handling).
 * Bis dahin wird ein statischer Dev-Token aus dem LocalStorage verwendet (nur Client-Side).
 */

export function getApiBaseUrl(): string {
  const url = process.env.NEXT_PUBLIC_API_URL;
  if (!url || url.length === 0) {
    // Fallback für lokale Entwicklung
    return 'http://localhost:8000';
  }
  return url.replace(/\/$/, '');
}

export class ApiError extends Error {
  readonly status: number;
  readonly payload: unknown;

  constructor(message: string, status: number, payload: unknown) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.payload = payload;
  }
}

type ApiFetchOptions = Omit<RequestInit, 'body'> & {
  body?: unknown;
  /** Unterdrückt automatisches JSON-Parsing (z.B. für File-Downloads). */
  raw?: boolean;
};

function resolveAuthToken(): string | null {
  // Wave 2a: echtes Supabase-Session-Token. Bis dahin nur Dev-Placeholder.
  if (typeof window === 'undefined') return null;
  try {
    return window.localStorage.getItem('touring_dev_token');
  } catch {
    return null;
  }
}

export async function apiFetch<T = unknown>(
  path: string,
  options: ApiFetchOptions = {},
): Promise<T> {
  const { body, headers, raw, ...rest } = options;
  const base = getApiBaseUrl();
  const url = path.startsWith('http') ? path : `${base}${path.startsWith('/') ? path : `/${path}`}`;

  const finalHeaders = new Headers(headers);
  if (body !== undefined && !finalHeaders.has('Content-Type')) {
    finalHeaders.set('Content-Type', 'application/json');
  }
  if (!finalHeaders.has('Accept')) {
    finalHeaders.set('Accept', 'application/json');
  }
  const token = resolveAuthToken();
  if (token && !finalHeaders.has('Authorization')) {
    finalHeaders.set('Authorization', `Bearer ${token}`);
  }

  const response = await fetch(url, {
    ...rest,
    headers: finalHeaders,
    body: body === undefined ? undefined : typeof body === 'string' ? body : JSON.stringify(body),
  });

  if (!response.ok) {
    let payload: unknown = null;
    try {
      payload = await response.json();
    } catch {
      try {
        payload = await response.text();
      } catch {
        payload = null;
      }
    }
    throw new ApiError(
      `API-Request fehlgeschlagen (${response.status}) ${response.statusText}`,
      response.status,
      payload,
    );
  }

  if (raw) {
    return response as unknown as T;
  }

  // 204 No Content
  if (response.status === 204) return undefined as T;

  const contentType = response.headers.get('content-type') ?? '';
  if (contentType.includes('application/json')) {
    return (await response.json()) as T;
  }
  return (await response.text()) as unknown as T;
}
