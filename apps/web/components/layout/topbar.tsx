'use client';

import { Bell, ChevronDown, Search } from 'lucide-react';
import { Input } from '@/components/ui/input';
import {
  Dropdown,
  DropdownContent,
  DropdownItem,
  DropdownLabel,
  DropdownSeparator,
  DropdownTrigger,
} from '@/components/ui/dropdown';
import { Badge } from '@/components/ui/badge';
import { t } from '@/lib/i18n';

export interface TourOption {
  id: string;
  name: string;
}

export interface TopbarProps {
  tours?: TourOption[];
  activeTourId?: string;
  onTourChange?: (id: string) => void;
  unreadAlerts?: number;
}

const DEFAULT_TOURS: TourOption[] = [
  { id: 'demo-herbst-2026', name: 'Herbsttour 2026' },
  { id: 'demo-festivals-2026', name: 'Festivals Sommer 2026' },
];

export function Topbar({
  tours = DEFAULT_TOURS,
  activeTourId = DEFAULT_TOURS[0]?.id,
  onTourChange,
  unreadAlerts = 0,
}: TopbarProps) {
  const activeTour = tours.find((tour) => tour.id === activeTourId) ?? tours[0];

  return (
    <header className="flex h-16 items-center gap-4 border-b border-border-subtle bg-bg-base px-6">
      <Dropdown>
        <DropdownTrigger className="inline-flex items-center gap-2 rounded-md border border-border-default bg-bg-elevated px-3 py-2 text-sm hover:bg-bg-overlay transition-colors">
          <span className="text-text-muted text-xs uppercase tracking-wide">Tour</span>
          <span className="text-text-primary font-medium">{activeTour?.name ?? '–'}</span>
          <ChevronDown className="h-4 w-4 text-text-muted" aria-hidden="true" />
        </DropdownTrigger>
        <DropdownContent align="start" className="min-w-[16rem]">
          <DropdownLabel>Meine Touren</DropdownLabel>
          {tours.map((tour) => (
            <DropdownItem key={tour.id} onClick={() => onTourChange?.(tour.id)}>
              {tour.name}
            </DropdownItem>
          ))}
          <DropdownSeparator />
          <DropdownItem>+ Neue Tour anlegen</DropdownItem>
        </DropdownContent>
      </Dropdown>

      <div className="relative flex-1 max-w-xl">
        <Search
          className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-text-muted"
          aria-hidden="true"
        />
        <Input
          type="search"
          placeholder={`${t('common.search')} (Venues, Städte, Dokumente ...)`}
          className="pl-9"
          aria-label={t('common.search')}
        />
      </div>

      <div className="flex items-center gap-2">
        <button
          type="button"
          className="relative inline-flex h-10 w-10 items-center justify-center rounded-md text-text-secondary hover:bg-bg-elevated hover:text-text-primary transition-colors"
          aria-label="Benachrichtigungen"
        >
          <Bell className="h-5 w-5" />
          {unreadAlerts > 0 && (
            <Badge variant="accent" className="absolute -top-1 -right-1 h-5 min-w-[1.25rem] justify-center px-1">
              {unreadAlerts > 9 ? '9+' : unreadAlerts}
            </Badge>
          )}
        </button>

        <Dropdown>
          <DropdownTrigger className="inline-flex items-center gap-2 rounded-md px-2 py-1 hover:bg-bg-elevated transition-colors">
            <div className="h-8 w-8 rounded-full bg-accent-muted/40 text-accent flex items-center justify-center text-sm font-semibold">
              MM
            </div>
            <ChevronDown className="h-4 w-4 text-text-muted" aria-hidden="true" />
          </DropdownTrigger>
          <DropdownContent align="end">
            <DropdownLabel>Konto</DropdownLabel>
            <DropdownItem>Profil</DropdownItem>
            <DropdownItem>Einstellungen</DropdownItem>
            <DropdownSeparator />
            <DropdownItem className="text-danger">{t('auth.sign_out')}</DropdownItem>
          </DropdownContent>
        </Dropdown>
      </div>
    </header>
  );
}
