'use client';

import { useEffect, useRef, useState, useCallback } from 'react';
import ReactMarkdown from 'react-markdown';
import { X, Send, Sparkles, User, AlertCircle } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { useChatStore } from '@/store/chat-store';
import { useChat } from '@/hooks/useChat';
import { ProposedChangeCard } from './proposed-change-card';
import type { ChatMessage } from '@/store/chat-store';

// ─── Typing-Indicator ────────────────────────────────────────────────────────

function TypingDots() {
  return (
    <div className="flex items-end gap-1 px-1 py-0.5">
      {[0, 1, 2].map((i) => (
        <span
          key={i}
          className="inline-block h-1.5 w-1.5 rounded-full bg-text-muted animate-bounce"
          style={{ animationDelay: `${i * 150}ms`, animationDuration: '0.9s' }}
        />
      ))}
    </div>
  );
}

// ─── Einzel-Message ──────────────────────────────────────────────────────────

function UserMessageBubble({ msg }: { msg: ChatMessage }) {
  const initials = 'MM'; // TODO: aus Auth-Context holen
  return (
    <div className="flex justify-end gap-2 px-3">
      <div className="max-w-[80%] flex flex-col items-end gap-1">
        <div className="rounded-2xl rounded-tr-sm bg-accent/15 border border-accent/25 px-4 py-2.5 text-sm text-text-primary leading-relaxed">
          {msg.content}
        </div>
        <span className="text-[10px] text-text-muted pr-1">
          {msg.timestamp.toLocaleTimeString('de-DE', { hour: '2-digit', minute: '2-digit' })}
        </span>
      </div>
      <div className="h-8 w-8 shrink-0 rounded-full bg-accent-muted/40 text-accent flex items-center justify-center text-xs font-semibold mt-0.5">
        {initials}
      </div>
    </div>
  );
}

function AssistantMessageBubble({ msg }: { msg: ChatMessage }) {
  return (
    <div className="flex justify-start gap-2 px-3">
      <div
        className={cn(
          'h-8 w-8 shrink-0 rounded-full flex items-center justify-center mt-0.5',
          msg.isError
            ? 'bg-danger/15 text-danger'
            : 'bg-bg-overlay border border-border-default text-accent',
        )}
      >
        {msg.isError ? (
          <AlertCircle className="h-4 w-4" />
        ) : (
          <Sparkles className="h-4 w-4" />
        )}
      </div>
      <div className="max-w-[85%] flex flex-col gap-2">
        <div
          className={cn(
            'rounded-2xl rounded-tl-sm px-4 py-2.5 text-sm leading-relaxed',
            msg.isError
              ? 'bg-danger/10 border border-danger/30 text-danger'
              : 'bg-bg-elevated border border-border-subtle text-text-primary',
          )}
        >
          <div className="prose prose-invert prose-sm max-w-none [&_p]:my-1 [&_ul]:my-1 [&_ol]:my-1 [&_li]:my-0.5 [&_code]:bg-bg-overlay [&_code]:px-1 [&_code]:rounded [&_code]:text-accent [&_code]:text-xs [&_pre]:bg-bg-overlay [&_pre]:rounded [&_pre]:p-2">
            <ReactMarkdown>{msg.content}</ReactMarkdown>
          </div>
        </div>

        {/* Proposed-Change-Cards */}
        {msg.proposedChanges && msg.proposedChanges.length > 0 && (
          <div className="flex flex-col gap-2">
            {msg.proposedChanges.map((change) => (
              <ProposedChangeCard key={change.id} change={change} />
            ))}
          </div>
        )}

        <span className="text-[10px] text-text-muted pl-1">
          {msg.timestamp.toLocaleTimeString('de-DE', { hour: '2-digit', minute: '2-digit' })}
        </span>
      </div>
    </div>
  );
}

// ─── Empty-State ─────────────────────────────────────────────────────────────

function EmptyState() {
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-4 px-6 text-center">
      <div className="h-12 w-12 rounded-full bg-accent/10 border border-accent/30 flex items-center justify-center">
        <Sparkles className="h-6 w-6 text-accent" />
      </div>
      <div>
        <p className="text-sm font-medium text-text-primary mb-1">KI-Assistent</p>
        <p className="text-xs text-text-muted leading-relaxed max-w-[220px]">
          Frag mich etwas zur Tour oder bitte mich, Änderungen vorzuschlagen — z.B.{' '}
          <span className="text-text-secondary">
            &ldquo;Verschiebe den Gig in München auf Freitag&rdquo;
          </span>
        </p>
      </div>
    </div>
  );
}

// ─── Chat-Panel ──────────────────────────────────────────────────────────────

interface ChatPanelProps {
  tourId: string;
  tourName?: string;
}

export function ChatPanel({ tourId, tourName }: ChatPanelProps) {
  const { messages, isLoading, isOpen, closeChat } = useChatStore();
  const { sendMessage } = useChat();

  const [input, setInput] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);

  // Auto-Scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  // Textarea auto-expand (1–4 Zeilen)
  const adjustTextareaHeight = useCallback(() => {
    const ta = textareaRef.current;
    if (!ta) return;
    ta.style.height = 'auto';
    const lineHeight = 20; // px
    const maxHeight = lineHeight * 4 + 16; // 4 Zeilen + Padding
    ta.style.height = `${Math.min(ta.scrollHeight, maxHeight)}px`;
  }, []);

  useEffect(() => {
    adjustTextareaHeight();
  }, [input, adjustTextareaHeight]);

  async function handleSend() {
    const trimmed = input.trim();
    if (!trimmed || isLoading) return;
    setInput('');
    await sendMessage(trimmed, tourId);
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      void handleSend();
    }
  }

  // Escape-Taste schließt Panel
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === 'Escape' && isOpen) closeChat();
    }
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [isOpen, closeChat]);

  return (
    <>
      {/* Overlay-Backdrop (nur mobile) */}
      {isOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/40 backdrop-blur-sm lg:hidden"
          onClick={closeChat}
          aria-hidden="true"
        />
      )}

      {/* Panel */}
      <aside
        ref={panelRef}
        aria-label="KI-Assistent Chat"
        className={cn(
          'fixed top-0 right-0 z-40 h-screen w-full max-w-[420px]',
          'flex flex-col bg-bg-base border-l border-border-subtle',
          'shadow-[−8px_0_32px_rgba(0,0,0,0.4)]',
          'transition-transform duration-300 ease-in-out',
          isOpen ? 'translate-x-0' : 'translate-x-full',
        )}
      >
        {/* Header */}
        <div className="flex items-center justify-between gap-3 px-4 py-3.5 border-b border-border-subtle">
          <div className="flex items-center gap-2.5">
            <div className="h-8 w-8 rounded-full bg-accent/10 border border-accent/30 flex items-center justify-center">
              <Sparkles className="h-4 w-4 text-accent" />
            </div>
            <div>
              <p className="text-sm font-semibold text-text-primary leading-none">KI-Assistent</p>
              {tourName && (
                <p className="text-[11px] text-text-muted mt-0.5">Tour: {tourName}</p>
              )}
            </div>
          </div>
          <Button
            variant="ghost"
            size="icon"
            onClick={closeChat}
            aria-label="Chat schließen"
            className="h-8 w-8 text-text-muted hover:text-text-primary"
          >
            <X className="h-4 w-4" />
          </Button>
        </div>

        {/* Messages-Area */}
        <div className="flex-1 overflow-y-auto py-4 flex flex-col gap-4 scroll-smooth">
          {messages.length === 0 ? (
            <EmptyState />
          ) : (
            <>
              {messages.map((msg) =>
                msg.role === 'user' ? (
                  <UserMessageBubble key={msg.id} msg={msg} />
                ) : (
                  <AssistantMessageBubble key={msg.id} msg={msg} />
                ),
              )}

              {/* Typing-Indicator */}
              {isLoading && (
                <div className="flex justify-start gap-2 px-3">
                  <div className="h-8 w-8 shrink-0 rounded-full bg-bg-overlay border border-border-default text-accent flex items-center justify-center mt-0.5">
                    <Sparkles className="h-4 w-4" />
                  </div>
                  <div className="rounded-2xl rounded-tl-sm bg-bg-elevated border border-border-subtle px-4 py-3">
                    <TypingDots />
                  </div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </>
          )}
        </div>

        {/* Input-Area */}
        <div className="border-t border-border-subtle p-3">
          <div className="flex items-end gap-2 rounded-xl border border-border-default bg-bg-elevated px-3 py-2 focus-within:border-accent/60 transition-colors">
            <textarea
              ref={textareaRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Nachricht an KI-Assistent …"
              rows={1}
              disabled={isLoading}
              className="flex-1 resize-none bg-transparent text-sm text-text-primary placeholder:text-text-muted outline-none leading-5 py-0.5 disabled:opacity-50"
              style={{ minHeight: '20px' }}
              aria-label="Nachricht eingeben"
            />
            <Button
              size="icon"
              variant="default"
              onClick={() => void handleSend()}
              disabled={!input.trim() || isLoading}
              aria-label="Nachricht senden"
              className="h-8 w-8 shrink-0 rounded-lg"
            >
              <Send className="h-3.5 w-3.5" />
            </Button>
          </div>
          <p className="mt-1.5 text-[10px] text-text-muted text-center">
            Enter zum Senden · Shift+Enter für neue Zeile
          </p>
        </div>
      </aside>
    </>
  );
}
