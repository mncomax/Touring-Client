'use client';

import { useState } from 'react';
import {
  MessageSquare,
  Cpu,
  Bell,
  FileSearch,
  CheckCircle2,
  XCircle,
  Clock,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { useChat } from '@/hooks/useChat';
import type {
  ProposedChange,
  ProposedChangeSource,
  ProposedChangeActionType,
} from '@/store/chat-store';

// ─── Helpers ─────────────────────────────────────────────────────────────────

const SOURCE_ICONS: Record<ProposedChangeSource, React.ReactNode> = {
  chat: <MessageSquare className="h-3.5 w-3.5" />,
  solver: <Cpu className="h-3.5 w-3.5" />,
  alert: <Bell className="h-3.5 w-3.5" />,
  extraction: <FileSearch className="h-3.5 w-3.5" />,
};

const SOURCE_LABELS: Record<ProposedChangeSource, string> = {
  chat: 'Chat',
  solver: 'Solver',
  alert: 'Alert',
  extraction: 'PDF-Extraktion',
};

const ACTION_LABELS: Record<ProposedChangeActionType, string> = {
  create: 'Erstellen',
  update: 'Ändern',
  delete: 'Löschen',
  reorder: 'Umsortieren',
};

const ENTITY_LABELS: Record<ProposedChange['entity_type'], string> = {
  tour: 'Tour',
  show: 'Show',
  venue: 'Venue',
  external_event: 'Ext. Termin',
};

function formatExpiresIn(expiresAt: string): string {
  const diff = new Date(expiresAt).getTime() - Date.now();
  if (diff <= 0) return 'Abgelaufen';
  const hours = Math.floor(diff / (1000 * 60 * 60));
  const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
  if (hours > 0) return `Läuft ab in ${hours}h ${minutes}min`;
  return `Läuft ab in ${minutes}min`;
}

function formatValue(v: unknown): string {
  if (v === null || v === undefined) return '–';
  if (typeof v === 'boolean') return v ? 'Ja' : 'Nein';
  if (typeof v === 'object') return JSON.stringify(v);
  return String(v);
}

// ─── Diff-Zeile ───────────────────────────────────────────────────────────────

interface DiffRowProps {
  field: string | null;
  oldValue: unknown;
  newValue: unknown;
  actionType: ProposedChangeActionType;
}

function DiffRow({ field, oldValue, newValue, actionType }: DiffRowProps) {
  const label = field ?? ACTION_LABELS[actionType];

  return (
    <div className="flex flex-col gap-0.5 py-1 border-b border-border-subtle last:border-0">
      <span className="text-[10px] font-medium uppercase tracking-wider text-text-muted">
        {label}
      </span>
      <div className="flex gap-2 text-xs flex-wrap">
        {actionType !== 'create' && oldValue !== undefined && oldValue !== null && (
          <span className="line-through text-danger/80 bg-danger/10 px-1.5 py-0.5 rounded">
            {formatValue(oldValue)}
          </span>
        )}
        {actionType !== 'delete' && newValue !== undefined && newValue !== null && (
          <span className="text-success bg-success/10 px-1.5 py-0.5 rounded">
            {formatValue(newValue)}
          </span>
        )}
        {actionType === 'delete' && (
          <span className="text-danger/80 italic">Wird gelöscht</span>
        )}
      </div>
    </div>
  );
}

// ─── Haupt-Komponente ─────────────────────────────────────────────────────────

interface ProposedChangeCardProps {
  change: ProposedChange;
}

export function ProposedChangeCard({ change }: ProposedChangeCardProps) {
  const { approveChange, rejectChange } = useChat();
  const [isPending, setIsPending] = useState(false);

  const isPendingStatus = change.status === 'pending';
  const isAccepted = change.status === 'accepted';
  const isRejected = change.status === 'rejected';

  const primaryActionType = change.actions[0]?.action ?? 'update';

  async function handleApprove() {
    setIsPending(true);
    await approveChange(change.id);
    setIsPending(false);
  }

  async function handleReject() {
    setIsPending(true);
    await rejectChange(change.id);
    setIsPending(false);
  }

  return (
    <div
      className={cn(
        'rounded-lg border-2 bg-bg-elevated text-sm transition-colors',
        isPendingStatus && 'border-accent/60',
        isAccepted && 'border-success/40',
        isRejected && 'border-border-subtle opacity-60',
      )}
    >
      {/* Header */}
      <div className="flex items-center justify-between gap-2 px-3 pt-3 pb-2">
        <div className="flex items-center gap-1.5">
          <span className="text-accent flex items-center gap-1">
            {SOURCE_ICONS[change.source]}
            <span className="text-[10px] font-medium uppercase tracking-wider text-text-muted">
              {SOURCE_LABELS[change.source]}
            </span>
          </span>
          <span className="text-text-muted text-[10px]">·</span>
          <span className="text-[11px] font-semibold text-text-secondary">
            {ENTITY_LABELS[change.entity_type]} — {ACTION_LABELS[primaryActionType]}
          </span>
        </div>

        {/* Status-Badge */}
        {isAccepted && (
          <span className="inline-flex items-center gap-1 text-[10px] font-medium text-success bg-success/10 border border-success/30 px-2 py-0.5 rounded-full">
            <CheckCircle2 className="h-3 w-3" />
            Angewendet
          </span>
        )}
        {isRejected && (
          <span className="inline-flex items-center gap-1 text-[10px] font-medium text-text-muted bg-bg-overlay border border-border-subtle px-2 py-0.5 rounded-full">
            <XCircle className="h-3 w-3" />
            Abgelehnt
          </span>
        )}
        {isPendingStatus && change.confidence !== null && change.confidence !== undefined && (
          <span
            className={cn(
              'text-[10px] font-medium px-2 py-0.5 rounded-full border',
              change.confidence >= 0.8
                ? 'text-success bg-success/10 border-success/30'
                : 'text-warning bg-warning/10 border-warning/30',
            )}
          >
            {Math.round(change.confidence * 100)}% Konfidenz
          </span>
        )}
      </div>

      {/* Diff-Ansicht */}
      {change.actions.length > 0 && (
        <div className="mx-3 mb-2 rounded border border-border-subtle bg-bg-overlay px-2 py-1">
          {change.actions.map((action, i) => (
            <DiffRow
              key={i}
              field={action.field}
              oldValue={action.old_value}
              newValue={action.new_value}
              actionType={action.action}
            />
          ))}
        </div>
      )}

      {/* Begründung */}
      {change.rationale && (
        <p className="mx-3 mb-2 text-xs text-text-secondary italic leading-relaxed">
          &ldquo;{change.rationale}&rdquo;
        </p>
      )}

      {/* Footer */}
      <div className="px-3 pb-3">
        {isPendingStatus ? (
          <div className="flex items-center justify-between gap-2">
            <div className="flex gap-2">
              <Button
                size="sm"
                variant="default"
                disabled={isPending}
                onClick={handleApprove}
                className="h-7 px-3 text-xs bg-accent text-bg-base hover:bg-accent-hover"
              >
                <CheckCircle2 className="h-3.5 w-3.5" />
                Bestätigen
              </Button>
              <Button
                size="sm"
                variant="danger"
                disabled={isPending}
                onClick={handleReject}
                className="h-7 px-3 text-xs"
              >
                <XCircle className="h-3.5 w-3.5" />
                Ablehnen
              </Button>
            </div>
            {change.expires_at && (
              <span className="inline-flex items-center gap-1 text-[10px] text-text-muted">
                <Clock className="h-3 w-3" />
                {formatExpiresIn(change.expires_at)}
              </span>
            )}
          </div>
        ) : (
          change.expires_at && (
            <span className="inline-flex items-center gap-1 text-[10px] text-text-muted">
              <Clock className="h-3 w-3" />
              {isAccepted ? 'Angewendet' : 'Abgelehnt'}
            </span>
          )
        )}
      </div>
    </div>
  );
}
