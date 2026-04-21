import { create } from 'zustand';
import { persist } from 'zustand/middleware';

interface TourStore {
  activeTourId: string | null;
  activeTourName: string | null;
  setActiveTour: (id: string, name: string) => void;
  clearActiveTour: () => void;
}

export const useTourStore = create<TourStore>()(
  persist(
    (set) => ({
      activeTourId: null,
      activeTourName: null,
      setActiveTour: (id, name) => set({ activeTourId: id, activeTourName: name }),
      clearActiveTour: () => set({ activeTourId: null, activeTourName: null }),
    }),
    {
      name: 'touring-active-tour',
    },
  ),
);
