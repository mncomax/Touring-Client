'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
  LayoutDashboard,
  Route as RouteIcon,
  MapPin,
  Calendar,
  FileText,
  Settings,
  User,
} from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import { cn } from '@/lib/utils';
import { t } from '@/lib/i18n';

interface NavItem {
  href: string;
  label: string;
  icon: LucideIcon;
}

const NAV_ITEMS: NavItem[] = [
  { href: '/dashboard', label: t('nav.dashboard'), icon: LayoutDashboard },
  { href: '/tours', label: t('nav.tours'), icon: RouteIcon },
  { href: '/venues', label: t('nav.venues'), icon: MapPin },
  { href: '/external-events', label: t('nav.external_events'), icon: Calendar },
  { href: '/documents', label: t('nav.documents'), icon: FileText },
  { href: '/settings', label: t('nav.settings'), icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="flex h-full w-60 flex-col border-r border-border-subtle bg-bg-elevated">
      <div className="flex h-16 items-center gap-2 px-5 border-b border-border-subtle">
        <div className="h-8 w-8 rounded-md bg-accent flex items-center justify-center text-bg-base font-bold">
          T
        </div>
        <div className="flex flex-col leading-tight">
          <span className="text-sm font-semibold text-text-primary">Touring</span>
          <span className="text-xs text-text-muted">Client v0.1</span>
        </div>
      </div>

      <nav className="flex-1 overflow-y-auto py-4 px-3" aria-label="Hauptnavigation">
        <ul className="space-y-1">
          {NAV_ITEMS.map((item) => {
            const active = pathname?.startsWith(item.href) ?? false;
            const Icon = item.icon;
            return (
              <li key={item.href}>
                <Link
                  href={item.href}
                  className={cn(
                    'flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors',
                    active
                      ? 'bg-accent-muted/30 text-accent'
                      : 'text-text-secondary hover:bg-bg-overlay hover:text-text-primary',
                  )}
                  aria-current={active ? 'page' : undefined}
                >
                  <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span className="truncate">{item.label}</span>
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>

      <div className="border-t border-border-subtle p-3">
        <button
          type="button"
          className="flex w-full items-center gap-3 rounded-md px-3 py-2 text-left text-sm text-text-secondary hover:bg-bg-overlay hover:text-text-primary transition-colors"
        >
          <div className="h-8 w-8 rounded-full bg-bg-overlay flex items-center justify-center">
            <User className="h-4 w-4" aria-hidden="true" />
          </div>
          <div className="flex-1 min-w-0">
            <div className="truncate text-text-primary text-sm">Max Mustermann</div>
            <div className="truncate text-xs text-text-muted">max@example.com</div>
          </div>
        </button>
      </div>
    </aside>
  );
}
