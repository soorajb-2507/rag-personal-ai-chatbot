import React, { useState, useRef, useEffect } from 'react';
import { Send, Square, Sparkles, Database, Trash2 } from 'lucide-react';
import { useApp } from '../context/AppContext';

export default function ChatInput({ onSendMessage, onStopGeneration, onClearChat, isGenerating = false }) {
  const [input, setInput] = useState('');
  const [useRag, setUseRag] = useState(true);
  const textareaRef = useRef(null);
  const { totalChunks, messages } = useApp();

  // Auto-resize textarea height
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 180)}px`;
    }
  }, [input]);

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleSubmit = () => {
    if (!input.trim() || isGenerating) return;
    onSendMessage(input.trim(), useRag);
    setInput('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  return (
    <div className="max-w-3xl mx-auto w-full px-4 pb-4">
      <div className="relative rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700/80 shadow-lg shadow-slate-900/5 focus-within:border-emerald-500 dark:focus-within:border-emerald-500 focus-within:ring-2 focus-within:ring-emerald-500/20 transition-all">
        {/* Text Input Area */}
        <textarea
          ref={textareaRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask anything about your uploaded documents... (Shift+Enter for new line)"
          rows={1}
          disabled={isGenerating}
          className="w-full bg-transparent px-4 pt-3.5 pb-2 text-sm text-slate-800 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none resize-none max-h-44 disabled:opacity-60"
        />

        {/* Toolbar & Controls */}
        <div className="flex items-center justify-between px-3 py-2 border-t border-slate-100 dark:border-slate-700/50 text-xs">
          {/* Left Toolbar: RAG Toggle & Clear Chat */}
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setUseRag(!useRag)}
              className={`flex items-center gap-1.5 px-2.5 py-1 rounded-lg font-medium transition-all ${
                useRag
                  ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/30'
                  : 'bg-slate-100 dark:bg-slate-700 text-slate-500 dark:text-slate-400 hover:text-slate-700'
              }`}
              title={useRag ? 'RAG Semantic Retrieval Enabled' : 'RAG Disabled (Direct Model Prompt)'}
            >
              <Database className="w-3.5 h-3.5" />
              <span>RAG {useRag ? 'ON' : 'OFF'}</span>
              {useRag && totalChunks > 0 && (
                <span className="text-[10px] font-mono opacity-80">({totalChunks} chunks)</span>
              )}
            </button>

            {messages.length > 0 && !isGenerating && (
              <button
                type="button"
                onClick={onClearChat}
                className="flex items-center gap-1 px-2 py-1 rounded-lg text-slate-400 hover:text-red-500 hover:bg-red-500/10 transition-colors"
                title="Clear current chat"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span className="hidden sm:inline text-[11px]">Clear</span>
              </button>
            )}
          </div>

          {/* Right Toolbar: Send or Stop Button */}
          <div className="flex items-center gap-2">
            {isGenerating ? (
              <button
                type="button"
                onClick={onStopGeneration}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-red-500 hover:bg-red-600 text-white font-medium shadow-sm transition-all"
              >
                <Square className="w-3.5 h-3.5 fill-current" />
                <span>Stop</span>
              </button>
            ) : (
              <button
                type="button"
                onClick={handleSubmit}
                disabled={!input.trim()}
                className="flex items-center justify-center w-8 h-8 rounded-xl bg-emerald-500 hover:bg-emerald-600 disabled:opacity-30 disabled:hover:bg-emerald-500 text-white shadow-sm transition-all"
                title="Send message"
              >
                <Send className="w-4 h-4" />
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
