/**
 * Logout-Handler — POST /auth/logout
 *
 * Beendet die Supabase-Session serverseitig und löscht den Auth-Cookie.
 * Leitet danach zur Login-Seite weiter.
 * POST verhindert versehentliches Logout durch Prefetch / GET-Crawler.
 */
import { createServerClient } from '@supabase/ssr';
import { cookies } from 'next/headers';
import { NextResponse, type NextRequest } from 'next/server';

export async function POST(request: NextRequest) {
  const cookieStore = await cookies();
  const supabase = createServerClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
    {
      cookies: {
        getAll() {
          return cookieStore.getAll();
        },
        setAll(cookiesToSet) {
          for (const { name, value, options } of cookiesToSet) {
            cookieStore.set(name, value, options);
          }
        },
      },
    },
  );

  await supabase.auth.signOut();

  const loginUrl = new URL('/auth/login', request.url);
  return NextResponse.redirect(loginUrl);
}
