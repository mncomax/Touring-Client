import { create } from 'zustand';

// ─── Domain-Typen (spiegeln Backend-Schemas wider) ───────────────────────────

export type ProposedChangeSource = 'chat' | 'alert' | 'solver' | 'extraction';
export type ProposedChangeEntityType = 'tour' | 'show' | 'venue' | 'external_event';
export type ProposedChangeStatus = 'pending' | 'accepted' | 'rejected';
export type ProposedChangeActionType = 'create' | 'update' | 'delete' | 'reorder';

export interface ProposedChangeAction {
  action: ProposedChangeActionType;
  field: string | null;
  old_value: unknown;
  new_value: unknown;
}

export interface ProposedChange {
  id: string;
  user_id: string;
  source: ProposedChangeSource;
  entity_type: ProposedChangeEntityType;
  entity_id: string;
  actions: ProposedChangeAction[];
  diff: Record<string, unknown> | null;
  rationale: string | null;
  confidence: number | null;
  status: ProposedChangeStatus;
  user_comment: string | null;
  resolved_at: string | null;
  created_at: string;
  /** Frontend-only: Ablaufdatum berechnet aus created_at + 24h */
  expires_at?: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  proposedChanges?: ProposedChange[];
  timestamp: Date;
  isError?: boolean;
}

// ─── Store ───────────────────────────────────────────────────────────────────

interface ChatStore {
  messages: ChatMessage[];
  isLoading: boolean;
  isOpen: boolean;
  addMessage: (msg: ChatMessage) => void;
  updateChangeStatus: (changeId: string, status: ProposedChangeStatus) => void;
  setLoading: (v: boolean) => void;
  toggleChat: () => void;
  openChat: () => void;
  closeChat: () => void;
  clearHistory: () => void;
}

export const useChatStore = create<ChatStore>()((set) => ({
  messages: [],
  isLoading: false,
  isOpen: false,

  addMessage: (msg) =>
    set((state) => ({ messages: [...state.messages, msg] })),

  updateChangeStatus: (changeId, status) =>
    set((state) => ({
      messages: state.messages.map((msg) =>
        msg.proposedChanges
          ? {
              ...msg,
              proposedChanges: msg.proposedChanges.map((c) =>
                c.id === changeId ? { ...c, status } : c,
              ),
            }
          : msg,
      ),
    })),

  setLoading: (v) => set({ isLoading: v }),

  toggleChat: () => set((state) => ({ isOpen: !state.isOpen })),

  openChat: () => set({ isOpen: true }),

  closeChat: () => set({ isOpen: false }),

  clearHistory: () => set({ messages: [] }),
}));
