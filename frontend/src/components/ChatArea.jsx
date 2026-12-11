import React, { useRef, useEffect } from 'react';
import { useApp } from '../context/AppContext';
import { streamChatResponse } from '../services/sse';
import { api } from '../services/api';
import MessageItem from './MessageItem';
import ChatInput from './ChatInput';
import TypingIndicator from './TypingIndicator';
import EmptyState from './EmptyState';
import StatusBanner from './StatusBanner';

export default function ChatArea() {
  const {
    activeConversationId,
    setActiveConversationId,
    messages,
    setMessages,
    isGenerating,
    setIsGenerating,
    refreshConversations,
    settings,
  } = useApp();

  const messagesEndRef = useRef(null);
  const abortControllerRef = useRef(null);

  // Auto-scroll to bottom of chat
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isGenerating]);

  // Send Message Handler
  const handleSendMessage = async (text, useRag = true, options = {}) => {
    const { regenerate = false } = options;
    if (!text.trim() || isGenerating) return;

    // 1. Add user message to state (skip if regenerating an existing turn)
    const userMsg = {
      id: `temp_user_${Date.now()}`,
      role: 'user',
      content: text,
      created_at: new Date().toISOString(),
    };

    // 2. Add placeholder assistant message
    const assistantMsgId = `temp_asst_${Date.now()}`;
    const assistantMsg = {
      id: assistantMsgId,
      role: 'assistant',
      content: '',
      sources: [],
      created_at: new Date().toISOString(),
      metrics: {},
    };

    if (regenerate) {
      // Replace trailing assistant message without duplicating user message
      setMessages((prev) => {
        const base = prev.length > 0 && prev[prev.length - 1].role === 'assistant'
          ? prev.slice(0, -1)
          : prev;
        return [...base, assistantMsg];
      });
    } else {
      setMessages((prev) => [...prev, userMsg, assistantMsg]);
    }
    setIsGenerating(true);

    const abortController = new AbortController();
    abortControllerRef.current = abortController;

    let assistantContent = '';
    let currentSources = [];

    await streamChatResponse({
      message: text,
      conversationId: activeConversationId,
      topK: settings?.top_k,
      similarityThreshold: settings?.similarity_threshold,
      useRag,
      regenerate,
      signal: abortController.signal,
      onStart: (data) => {
        if (data.conversation_id && data.conversation_id !== activeConversationId) {
          setActiveConversationId(data.conversation_id);
          refreshConversations();
        }
      },
      onMeta: (data) => {
        currentSources = data.sources || [];
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantMsgId
              ? { ...m, sources: currentSources }
              : m
          )
        );
      },
      onToken: (token) => {
        assistantContent += token;
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantMsgId
              ? { ...m, content: assistantContent }
              : m
          )
        );
      },
      onDone: (data) => {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantMsgId
              ? {
                  ...m,
                  content: assistantContent || m.content,
                  sources: currentSources,
                  duration_seconds: data.duration_seconds,
                  metrics: { ...m.metrics, duration_seconds: data.duration_seconds },
                }
              : m
          )
        );
        setIsGenerating(false);
        abortControllerRef.current = null;
        refreshConversations();
      },
      onError: (err) => {
        console.error('Chat generation error:', err);
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantMsgId
              ? {
                  ...m,
                  content:
                    assistantContent ||
                    `⚠️ **Error:** Failed to generate response (${err.message}). Please check server logs.`,
                }
              : m
          )
        );
        setIsGenerating(false);
        abortControllerRef.current = null;
      },
    });
  };

  const handleStopGeneration = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
      setIsGenerating(false);
    }
  };

  const handleRegenerate = () => {
    if (messages.length < 2 || isGenerating) return;
    // Find last user message
    const lastUserMessage = [...messages].reverse().find((m) => m.role === 'user');
    if (lastUserMessage) {
      handleSendMessage(lastUserMessage.content, true, { regenerate: true });
    }
  };

  const handleClearChat = async () => {
    if (activeConversationId) {
      try {
        await api.clearConversationMessages(activeConversationId);
      } catch (err) {
        console.error('Failed to clear conversation messages:', err);
      }
    }
    setMessages([]);
  };

  return (
    <div className="flex-1 flex flex-col h-full overflow-hidden relative">
      {/* Top Warning Banner for Ollama status */}
      <StatusBanner />

      {/* Message List or Empty State */}
      <div className="flex-1 overflow-y-auto">
        {messages.length === 0 ? (
          <EmptyState onSelectPrompt={(p) => handleSendMessage(p)} />
        ) : (
          <div className="pb-4">
            {messages.map((msg, idx) => (
              <MessageItem
                key={msg.id || idx}
                message={msg}
                isLast={idx === messages.length - 1}
                isGenerating={isGenerating}
                onRegenerate={handleRegenerate}
              />
            ))}
            {isGenerating && messages[messages.length - 1]?.content === '' && (
              <TypingIndicator />
            )}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Bottom Chat Input */}
      <div className="shrink-0 bg-gradient-to-t from-slate-50 dark:from-[#0b0f19] via-slate-50/80 dark:via-[#0b0f19]/80 to-transparent pt-4">
        <ChatInput
          onSendMessage={handleSendMessage}
          onStopGeneration={handleStopGeneration}
          onClearChat={handleClearChat}
          isGenerating={isGenerating}
        />
      </div>
    </div>
  );
}
