'use client';

import { create } from 'zustand';

/**
 * Minimaler Toast-Store (Zustand).
 * Toaster-Komponente (siehe toaster.tsx) liest aus diesem Store.
 */

export type ToastVariant = 'default' | 'success' | 'warning' | 'danger' | 'info';

export interface ToastData {
  id: string;
  title?: string;
  description?: string;
  variant: ToastVariant;
  durationMs: number;
}

interface ToastStore {
  toasts: ToastData[];
  push: (toast: Omit<ToastData, 'id' | 'variant' | 'durationMs'> & Partial<Pick<ToastData, 'variant' | 'durationMs'>>) => string;
  dismiss: (id: string) => void;
  clear: () => void;
}

function generateId(): string {
  return `toast-${Date.now()}-${Math.floor(Math.random() * 10_000)}`;
}

export const useToastStore = create<ToastStore>((set, get) => ({
  toasts: [],
  push: (toast) => {
    const id = generateId();
    const entry: ToastData = {
      id,
      title: toast.title,
      description: toast.description,
      variant: toast.variant ?? 'default',
      durationMs: toast.durationMs ?? 4000,
    };
    set((state) => ({ toasts: [...state.toasts, entry] }));
    if (entry.durationMs > 0 && typeof window !== 'undefined') {
      window.setTimeout(() => get().dismiss(id), entry.durationMs);
    }
    return id;
  },
  dismiss: (id) => set((state) => ({ toasts: state.toasts.filter((t) => t.id !== id) })),
  clear: () => set({ toasts: [] }),
}));

/** Convenience-API: `toast.success('Gespeichert')`. */
export const toast = {
  show: (title: string, description?: string) =>
    useToastStore.getState().push({ title, description, variant: 'default' }),
  success: (title: string, description?: string) =>
    useToastStore.getState().push({ title, description, variant: 'success' }),
  warning: (title: string, description?: string) =>
    useToastStore.getState().push({ title, description, variant: 'warning' }),
  error: (title: string, description?: string) =>
    useToastStore.getState().push({ title, description, variant: 'danger' }),
  info: (title: string, description?: string) =>
    useToastStore.getState().push({ title, description, variant: 'info' }),
  dismiss: (id: string) => useToastStore.getState().dismiss(id),
};
