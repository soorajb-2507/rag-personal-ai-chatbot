import React from 'react';
import { AlertTriangle, Terminal, CheckCircle2, RefreshCw } from 'lucide-react';
import { useApp } from '../context/AppContext';

export default function StatusBanner() {
  const { health, refreshHealth } = useApp();

  if (!health || (health.ollama_connected && health.ollama_model_available)) {
    return null;
  }

  const isConnectedNoModel = health.ollama_connected && !health.ollama_model_available;

  return (
    <div className="bg-amber-500/10 border-b border-amber-500/30 text-amber-900 dark:text-amber-200 px-4 py-2.5 text-xs">
      <div className="max-w-4xl mx-auto flex flex-col sm:flex-row items-start sm:items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-amber-500 shrink-0" />
          {isConnectedNoModel ? (
            <span>
              <strong>Ollama Model Missing:</strong> Ollama is running, but <code className="bg-amber-500/20 px-1.5 py-0.5 rounded font-mono text-[11px]">{health.ollama_model || 'llama3.2'}</code> is not installed. Using extractive fallback. Run <code className="bg-amber-500/20 px-1.5 py-0.5 rounded font-mono text-[11px]">ollama pull {health.ollama_model || 'llama3.2'}</code> in terminal or select an installed model in Settings.
            </span>
          ) : (
            <span>
              <strong>Ollama is Offline:</strong> Local LLM generation is currently in extractive fallback mode. To enable full generative AI, run <code className="bg-amber-500/20 px-1.5 py-0.5 rounded font-mono text-[11px]">ollama serve</code> and <code className="bg-amber-500/20 px-1.5 py-0.5 rounded font-mono text-[11px]">ollama run {health.ollama_model || 'llama3.2'}</code> in terminal.
            </span>
          )}
        </div>
        <button
          onClick={refreshHealth}
          className="flex items-center gap-1 px-2.5 py-1 rounded bg-amber-500/20 hover:bg-amber-500/30 font-medium text-[11px] transition-colors shrink-0"
        >
          <RefreshCw className="w-3 h-3" /> Reconnect
        </button>
      </div>
    </div>
  );
}
