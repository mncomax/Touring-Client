'use client';

import { useAuth } from '@/hooks/useAuth';
import { Skeleton } from '@/components/ui/skeleton';

export default function SettingsPage() {
  const { user, loading } = useAuth();

  return (
    <div className="flex flex-col gap-8 p-8">
      <h1 className="text-2xl font-bold text-text-primary">Einstellungen</h1>

      <section className="max-w-md rounded-xl border border-border-subtle bg-bg-elevated p-6">
        <h2 className="mb-4 text-sm font-semibold uppercase tracking-wide text-text-muted">
          Mein Konto
        </h2>
        {loading ? (
          <div className="flex flex-col gap-3">
            <Skeleton className="h-5 w-48" />
            <Skeleton className="h-4 w-64" />
          </div>
        ) : user ? (
          <dl className="flex flex-col gap-3 text-sm">
            <div className="flex items-center gap-2">
              <dt className="w-20 shrink-0 text-text-muted">Name</dt>
              <dd className="text-text-primary">
                {user.user_metadata?.['full_name'] ?? user.user_metadata?.['name'] ?? '–'}
              </dd>
            </div>
            <div className="flex items-center gap-2">
              <dt className="w-20 shrink-0 text-text-muted">E-Mail</dt>
              <dd className="text-text-primary">{user.email ?? '–'}</dd>
            </div>
            <div className="flex items-center gap-2">
              <dt className="w-20 shrink-0 text-text-muted">User-ID</dt>
              <dd className="font-mono text-xs text-text-muted">{user.id}</dd>
            </div>
          </dl>
        ) : (
          <p className="text-sm text-text-muted">Keine Sitzung aktiv.</p>
        )}
      </section>

      <section className="max-w-md rounded-xl border border-dashed border-border-subtle bg-bg-elevated/50 p-6">
        <div className="text-xs uppercase tracking-wide text-text-muted">Weitere Einstellungen</div>
        <div className="mt-2 text-sm text-text-muted">Folgt in Wave 3i.</div>
      </section>
    </div>
  );
}
