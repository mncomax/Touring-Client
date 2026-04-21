'use client';

import { CheckCircle2, AlertCircle, Loader2, Play } from 'lucide-react';
import { useSolverJobStatus, type JobRead } from '@/hooks/useTour';

interface SolverStatusBarProps {
  activeJob: JobRead | null;
}

export function SolverStatusBar({ activeJob }: SolverStatusBarProps) {
  const { data: job } = useSolverJobStatus(activeJob?.id ?? null);

  const current = job ?? activeJob;

  if (!current) {
    return (
      <div className="flex items-center gap-2 text-xs text-text-muted">
        <Play className="h-3.5 w-3.5 shrink-0" />
        <span>Noch kein Solver-Lauf</span>
      </div>
    );
  }

  if (current.status === 'pending' || current.status === 'running') {
    return (
      <div className="space-y-1.5">
        <div className="flex items-center gap-2 text-xs text-text-secondary">
          <Loader2 className="h-3.5 w-3.5 animate-spin shrink-0 text-accent" />
          <span>
            {current.status === 'pending' ? 'Solver in Warteschlange…' : 'Solver läuft…'}
          </span>
        </div>
        {/* Unbestimmter Fortschrittsbalken */}
        <div className="h-1.5 w-full rounded-full bg-bg-overlay overflow-hidden">
          <div className="h-full bg-accent rounded-full animate-[progress_1.5s_ease-in-out_infinite]" />
        </div>
      </div>
    );
  }

  if (current.status === 'success') {
    const solveMs =
      current.completed_at && current.started_at
        ? Math.round(
            (new Date(current.completed_at).getTime() -
              new Date(current.started_at).getTime()) /
              1000,
          )
        : null;

    return (
      <div className="flex items-center gap-2 text-xs text-success">
        <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
        <span>
          Route berechnet ✓
          {solveMs !== null && (
            <span className="text-text-muted ml-1">({solveMs}s)</span>
          )}
        </span>
      </div>
    );
  }

  if (current.status === 'failed') {
    return (
      <div className="flex items-start gap-2 text-xs text-danger">
        <AlertCircle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
        <span>Fehler: {current.error ?? 'Unbekannter Fehler'}</span>
      </div>
    );
  }

  return null;
}
