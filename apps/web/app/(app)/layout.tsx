'use client';

import 'maplibre-gl/dist/maplibre-gl.css';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useRef } from 'react';

/**
 * Layout für alle App-Seiten hinter dem Auth-Gate.
 * Stellt den React-Query-Client für alle Child-Komponenten bereit.
 * useRef stellt sicher, dass der QueryClient nur einmal pro Render-Baum erzeugt wird.
 */
export default function AppLayout({ children }: { children: React.ReactNode }) {
  const queryClientRef = useRef<QueryClient | null>(null);
  if (queryClientRef.current === null) {
    queryClientRef.current = new QueryClient({
      defaultOptions: {
        queries: {
          staleTime: 30_000,
          retry: 1,
        },
      },
    });
  }

  return (
    <QueryClientProvider client={queryClientRef.current}>
      {children}
    </QueryClientProvider>
  );
}
