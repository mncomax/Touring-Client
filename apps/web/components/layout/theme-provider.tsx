'use client';

import { createContext, useContext, type ReactNode } from 'react';

/**
 * Minimaler Theme-Provider.
 * V1 unterstützt ausschließlich Dark-Mode (siehe Tailwind-Config + layout.tsx).
 * Ein Light-Mode oder System-Mode kommt frühestens in Wave 4.
 */

type Theme = 'dark';

interface ThemeContextValue {
  theme: Theme;
}

const ThemeContext = createContext<ThemeContextValue>({ theme: 'dark' });

export function ThemeProvider({ children }: { children: ReactNode }) {
  return <ThemeContext.Provider value={{ theme: 'dark' }}>{children}</ThemeContext.Provider>;
}

export function useTheme(): ThemeContextValue {
  return useContext(ThemeContext);
}
