import { createBrowserClient as _createBrowserClient } from '@supabase/ssr';
import type { SupabaseClient } from '@supabase/supabase-js';

/**
 * Browser-seitiger Supabase-Client (für Client Components und Hooks).
 * Liest Session aus Cookies, damit SSR und Client synchron bleiben.
 */
export function createBrowserClient(): SupabaseClient {
  return _createBrowserClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
  );
}
