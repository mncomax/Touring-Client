'use client';

import type { ReactNode } from 'react';
import { Sidebar } from './sidebar';
import { Topbar } from './topbar';
import { ThemeProvider } from './theme-provider';
import { Toaster } from '@/components/ui/toaster';

export interface AppShellProps {
  children: ReactNode;
}

/**
 * Haupt-Layout-Shell der Anwendung.
 * Kombiniert Theme-Provider, Sidebar (links), Topbar (oben), Haupt-Content und Toaster.
 */
export function AppShell({ children }: AppShellProps) {
  return (
    <ThemeProvider>
      <div className="flex h-screen w-full bg-bg-base text-text-primary">
        <Sidebar />
        <div className="flex flex-1 flex-col overflow-hidden">
          <Topbar />
          <main className="flex-1 overflow-auto">{children}</main>
        </div>
        <Toaster />
      </div>
    </ThemeProvider>
  );
}
