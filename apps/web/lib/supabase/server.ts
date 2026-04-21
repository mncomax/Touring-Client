import { createServerClient as _createServerClient } from '@supabase/ssr';
import type { ReadonlyRequestCookies } from 'next/dist/server/web/spec-extension/adapters/request-cookies';
import type { SupabaseClient } from '@supabase/supabase-js';

/**
 * Server-seitiger Supabase-Client für Server Components und Route Handlers.
 * Benötigt den Cookie-Store aus `next/headers` (muss await cookies() sein).
 *
 * Schreibzugriffe auf Cookies funktionieren nur in Route Handlers und
 * Middleware — in reinen Server Components werden sie still ignoriert.
 */
export function createServerClient(cookieStore: ReadonlyRequestCookies): SupabaseClient {
  return _createServerClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
    {
      cookies: {
        getAll() {
          return cookieStore.getAll();
        },
        setAll(cookiesToSet) {
          try {
            for (const { name, value, options } of cookiesToSet) {
              cookieStore.set(name, value, options);
            }
          } catch {
            // In Server Components nicht möglich — Middleware übernimmt das Cookie-Refresh.
          }
        },
      },
    },
  );
}
