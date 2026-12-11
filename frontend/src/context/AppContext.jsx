import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { api } from '../services/api';

const AppContext = createContext();

export function AppProvider({ children }) {
  // Navigation
  const [activeTab, setActiveTab] = useState('chat'); // 'chat' | 'documents' | 'settings' | 'debug' | 'eval'

  // Conversations & Chat
  const [conversations, setConversations] = useState([]);
  const [activeConversationId, setActiveConversationId] = useState(null);
  const [activeConversation, setActiveConversation] = useState(null);
  const [messages, setMessages] = useState([]);
  const [isLoadingMessages, setIsLoadingMessages] = useState(false);

  // Documents
  const [documents, setDocuments] = useState([]);
  const [totalChunks, setTotalChunks] = useState(0);
  const [isLoadingDocs, setIsLoadingDocs] = useState(false);

  // Health & System Info
  const [health, setHealth] = useState(null);
  const [settings, setSettings] = useState(null);

  // Streaming State
  const [isGenerating, setIsGenerating] = useState(false);

  // Load initial data
  const refreshHealth = useCallback(async () => {
    try {
      const data = await api.getHealth();
      setHealth(data);
      setTotalChunks(data.total_chunks || 0);
    } catch (err) {
      console.warn('Health check failed:', err);
    }
  }, []);

  const refreshDocuments = useCallback(async () => {
    setIsLoadingDocs(true);
    try {
      const data = await api.getDocuments();
      setDocuments(data.documents || []);
      setTotalChunks(data.total_chunks || 0);
    } catch (err) {
      console.error('Failed to load documents:', err);
    } finally {
      setIsLoadingDocs(false);
    }
  }, []);

  const refreshConversations = useCallback(async () => {
    try {
      const convList = await api.getConversations();
      setConversations(convList || []);
      return convList;
    } catch (err) {
      console.error('Failed to load conversations:', err);
      return [];
    }
  }, []);

  const refreshSettings = useCallback(async () => {
    try {
      const data = await api.getSettings();
      setSettings(data);
    } catch (err) {
      console.error('Failed to load settings:', err);
    }
  }, []);

  // Select conversation and load messages
  const selectConversation = useCallback(async (convId) => {
    if (!convId) {
      setActiveConversationId(null);
      setActiveConversation(null);
      setMessages([]);
      return;
    }

    setActiveConversationId(convId);
    setIsLoadingMessages(true);
    try {
      const detail = await api.getConversation(convId);
      setActiveConversation(detail);
      setMessages(detail.messages || []);
    } catch (err) {
      console.error('Failed to load conversation details:', err);
      setMessages([]);
    } finally {
      setIsLoadingMessages(false);
    }
  }, []);

  const createNewChat = useCallback(() => {
    setActiveConversationId(null);
    setActiveConversation(null);
    setMessages([]);
    setActiveTab('chat');
  }, []);

  const deleteConversation = useCallback(async (convId) => {
    try {
      await api.deleteConversation(convId);
      setConversations(prev => prev.filter(c => c.id !== convId));
      if (activeConversationId === convId) {
        createNewChat();
      }
    } catch (err) {
      console.error('Failed to delete conversation:', err);
    }
  }, [activeConversationId, createNewChat]);

  // Initial mount load with cold-start retry so transient proxy 500s during backend boot don't fail startup
  useEffect(() => {
    let cancelled = false;

    async function bootstrap() {
      const maxRetries = 6;
      for (let attempt = 0; attempt < maxRetries; attempt++) {
        if (cancelled) return;
        try {
          const healthData = await api.getHealth();
          if (cancelled) return;
          setHealth(healthData);
          setTotalChunks(healthData.total_chunks || 0);
          break;
        } catch {
          if (attempt < maxRetries - 1) {
            await new Promise((r) => setTimeout(r, 1200));
          }
        }
      }

      if (cancelled) return;
      await Promise.all([
        refreshDocuments(),
        refreshConversations().then((list) => {
          if (!cancelled && list && list.length > 0) {
            selectConversation(list[0].id);
          }
        }),
        refreshSettings(),
      ]);
    }

    bootstrap();

    const interval = setInterval(refreshHealth, 15000); // Polling health every 15s
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, [refreshHealth, refreshDocuments, refreshConversations, refreshSettings, selectConversation]);

  return (
    <AppContext.Provider
      value={{
        activeTab,
        setActiveTab,
        conversations,
        activeConversationId,
        setActiveConversationId,
        activeConversation,
        messages,
        setMessages,
        isLoadingMessages,
        documents,
        totalChunks,
        isLoadingDocs,
        health,
        settings,
        isGenerating,
        setIsGenerating,
        selectConversation,
        createNewChat,
        deleteConversation,
        refreshDocuments,
        refreshConversations,
        refreshHealth,
        refreshSettings,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useApp must be used within an AppProvider');
  }
  return context;
}
