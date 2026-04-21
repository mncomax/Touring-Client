'use client';

import { useCallback } from 'react';
import { v4 as uuidv4 } from 'uuid';
import { apiFetch } from '@/lib/api';
import {
  useChatStore,
  type ChatMessage,
  type ProposedChange,
} from '@/store/chat-store';

// ─── Response-Typen (entsprechen LlmChatResponse aus Backend) ────────────────

interface LlmChatResponse {
  message: string;
  proposed_changes: ProposedChange[];
  model: string | null;
  usage: { prompt_tokens: number; completion_tokens: number; cost_usd: number } | null;
}

interface ApproveResponse {
  id: string;
  status: 'accepted';
}

interface RejectResponse {
  id: string;
  status: 'rejected';
}

// ─── Hook ────────────────────────────────────────────────────────────────────

export function useChat() {
  const { addMessage, setLoading, updateChangeStatus, messages } = useChatStore();

  const sendMessage = useCallback(
    async (content: string, tourId: string) => {
      // Optimistisch: User-Message sofort anzeigen
      const userMsg: ChatMessage = {
        id: uuidv4(),
        role: 'user',
        content,
        timestamp: new Date(),
      };
      addMessage(userMsg);
      setLoading(true);

      try {
        // History aufbauen (ohne Error-Messages ans Backend schicken)
        const history = messages
          .filter((m) => !m.isError)
          .map((m) => ({ role: m.role, content: m.content }));

        const response = await apiFetch<LlmChatResponse>('/llm/chat', {
          method: 'POST',
          body: {
            message: content,
            tour_id: tourId,
            history,
          },
        });

        // Expires-at auf 24h nach created_at setzen (Backend-seitig nicht immer vorhanden)
        const changesWithExpiry: ProposedChange[] = (response.proposed_changes ?? []).map((c) => ({
          ...c,
          expires_at: new Date(
            new Date(c.created_at).getTime() + 24 * 60 * 60 * 1000,
          ).toISOString(),
        }));

        const assistantMsg: ChatMessage = {
          id: uuidv4(),
          role: 'assistant',
          content: response.message,
          proposedChanges: changesWithExpiry.length > 0 ? changesWithExpiry : undefined,
          timestamp: new Date(),
        };
        addMessage(assistantMsg);
      } catch (err) {
        const errorMsg: ChatMessage = {
          id: uuidv4(),
          role: 'assistant',
          content:
            err instanceof Error && err.message.includes('429')
              ? 'KI-Quote erschöpft. Bitte versuche es später erneut.'
              : 'Der KI-Service ist momentan nicht verfügbar. Bitte versuche es später erneut.',
          timestamp: new Date(),
          isError: true,
        };
        addMessage(errorMsg);
      } finally {
        setLoading(false);
      }
    },
    [addMessage, setLoading, messages],
  );

  const approveChange = useCallback(
    async (changeId: string) => {
      // Optimistisch updaten
      updateChangeStatus(changeId, 'accepted');
      try {
        await apiFetch<ApproveResponse>(`/proposed-changes/${changeId}/approve`, {
          method: 'POST',
        });
      } catch {
        // Bei Fehler: Status zurücksetzen
        updateChangeStatus(changeId, 'pending');
      }
    },
    [updateChangeStatus],
  );

  const rejectChange = useCallback(
    async (changeId: string) => {
      updateChangeStatus(changeId, 'rejected');
      try {
        await apiFetch<RejectResponse>(`/proposed-changes/${changeId}/reject`, {
          method: 'POST',
        });
      } catch {
        updateChangeStatus(changeId, 'pending');
      }
    },
    [updateChangeStatus],
  );

  return { sendMessage, approveChange, rejectChange };
}
