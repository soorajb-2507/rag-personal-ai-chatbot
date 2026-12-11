import React, { useState } from 'react';
import { Menu, MessageSquare, Files, Settings as SettingsIcon, Terminal, BarChart3, Bot } from 'lucide-react';
import { AppProvider, useApp } from './context/AppContext';
import { ThemeProvider } from './context/ThemeContext';
import Sidebar from './components/Sidebar';
import ChatArea from './components/ChatArea';
import DocumentsPage from './pages/DocumentsPage';
import SettingsPage from './pages/SettingsPage';
import DebugPage from './pages/DebugPage';
import EvaluationPage from './pages/EvaluationPage';

function MainLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { activeTab, setActiveTab, health } = useApp();

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-50 dark:bg-[#0b0f19] text-slate-900 dark:text-slate-100">
      {/* Sidebar */}
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col h-full min-w-0 relative">
        {/* Mobile Header Bar */}
        <header className="lg:hidden h-14 border-b border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-900/80 backdrop-blur px-4 flex items-center justify-between shrink-0 z-20">
          <button
            onClick={() => setSidebarOpen(true)}
            aria-label="Open navigation menu"
            className="p-2 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 rounded-xl transition-colors"
          >
            <Menu className="w-5 h-5" />
          </button>

          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded-lg bg-emerald-500 flex items-center justify-center text-white text-xs">
              <Bot className="w-4 h-4" />
            </div>
            <span className="font-semibold text-xs text-slate-900 dark:text-white">
              Personal AI <span className="text-emerald-500 font-mono">RAG</span>
            </span>
          </div>

          <div className="flex items-center gap-1">
            <span
              title={
                !health?.ollama_connected
                  ? 'Ollama Offline'
                  : health?.ollama_model_available
                  ? 'Ollama Online'
                  : 'Ollama Model Missing'
              }
              className={`w-2 h-2 rounded-full ${
                health?.ollama_connected && health?.ollama_model_available
                  ? 'bg-emerald-500'
                  : 'bg-amber-500'
              }`}
            />
          </div>
        </header>

        {/* Dynamic Main Workspace View */}
        <main className="flex-1 flex flex-col h-[calc(100vh-3.5rem)] lg:h-screen overflow-hidden">
          {activeTab === 'chat' && <ChatArea />}
          {activeTab === 'documents' && <DocumentsPage />}
          {activeTab === 'settings' && <SettingsPage />}
          {activeTab === 'debug' && <DebugPage />}
          {activeTab === 'eval' && <EvaluationPage />}
        </main>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <ThemeProvider>
      <AppProvider>
        <MainLayout />
      </AppProvider>
    </ThemeProvider>
  );
}
