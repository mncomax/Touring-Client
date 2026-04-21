'use client';

import Link from 'next/link';
import { PlusCircle, Upload, MessageSquare } from 'lucide-react';
import { TourStatsBar } from './components/tour-stats-bar';

function getGreeting(): string {
  const hour = new Date().getHours();
  if (hour >= 5 && hour < 12) return 'Guten Morgen';
  if (hour >= 12 && hour < 18) return 'Guten Tag';
  return 'Guten Abend';
}

interface QuickActionProps {
  href: string;
  icon: React.ReactNode;
  label: string;
  description: string;
}

function QuickAction({ href, icon, label, description }: QuickActionProps) {
  return (
    <Link
      href={href}
      className="flex items-start gap-4 rounded-xl border border-border-subtle bg-bg-elevated p-5 transition-colors hover:border-border-default hover:bg-bg-overlay"
    >
      <span className="mt-0.5 text-accent">{icon}</span>
      <div>
        <div className="text-sm font-semibold text-text-primary">{label}</div>
        <div className="mt-0.5 text-xs text-text-muted">{description}</div>
      </div>
    </Link>
  );
}

function PlaceholderSection({ title }: { title: string }) {
  return (
    <div className="rounded-xl border border-dashed border-border-subtle bg-bg-elevated/50 p-6">
      <div className="text-xs uppercase tracking-wide text-text-muted">{title}</div>
      <div className="mt-2 text-sm text-text-muted">Folgt in Wave 3b–3i</div>
    </div>
  );
}

export default function DashboardPage() {
  const greeting = getGreeting();

  return (
    <div className="flex flex-col gap-8 p-8">
      <div>
        <h1 className="text-2xl font-bold text-text-primary">
          {greeting}!
        </h1>
        <p className="mt-1 text-sm text-text-muted">
          Hier ist deine Tourübersicht für heute.
        </p>
      </div>

      <TourStatsBar />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <QuickAction
          href="/tours"
          icon={<PlusCircle className="h-5 w-5" aria-hidden="true" />}
          label="Neue Tour anlegen"
          description="Erstelle eine neue Tournee und plane Venues & Shows."
        />
        <QuickAction
          href="/documents"
          icon={<Upload className="h-5 w-5" aria-hidden="true" />}
          label="Venue hochladen"
          description="PDF-Vertrag oder Angebot hochladen – KI extrahiert die Deals."
        />
        <QuickAction
          href="#chat"
          icon={<MessageSquare className="h-5 w-5" aria-hidden="true" />}
          label="Chat öffnen"
          description="Stelle Fragen zur Tour oder lass die KI Vorschläge machen."
        />
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <PlaceholderSection title="Karten-Widget" />
        <PlaceholderSection title="Aktuelle Alerts" />
      </div>
    </div>
  );
}
