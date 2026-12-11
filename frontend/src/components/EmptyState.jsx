import React from 'react';
import { UploadCloud, MessageSquare, ShieldCheck, Cpu, Database, Sparkles, ArrowRight } from 'lucide-react';
import { useApp } from '../context/AppContext';

export default function EmptyState({ onSelectPrompt }) {
  const { setActiveTab, documents, totalChunks } = useApp();

  const samplePrompts = [
    "What is the main topic or objective of my uploaded documents?",
    "Summarize the key findings, conclusions, and takeaways.",
    "What algorithms, architectures, or methodologies are described?",
    "List the important technical concepts mentioned in the text."
  ];

  return (
    <div className="max-w-3xl mx-auto px-4 py-5 sm:py-7 flex flex-col items-center text-center animate-fadeIn">
      {/* Hero Icon Badge */}
      <div className="w-12 h-12 sm:w-14 sm:h-14 rounded-2xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-500 mb-3 sm:mb-4 shadow-lg shadow-emerald-500/5">
        <Sparkles className="w-6 h-6 sm:w-7 sm:h-7" />
      </div>

      {/* Main Titles */}
      <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900 dark:text-white mb-2">
        Your Personal AI Knowledge Base
      </h1>
      <p className="text-sm sm:text-base text-slate-600 dark:text-slate-400 max-w-lg mb-6">
        Upload your documents and ask questions about them using local Retrieval-Augmented Generation (RAG).
      </p>

      {/* Privacy Guarantee Pill */}
      <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-slate-100 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 text-xs text-slate-600 dark:text-slate-300 mb-4 sm:mb-5 shadow-sm">
        <ShieldCheck className="w-4 h-4 text-emerald-500 shrink-0" />
        <span>Your documents stay 100% private on your computer. No cloud API required.</span>
      </div>

      {/* Primary Action Buttons */}
      <div className="flex flex-wrap items-center justify-center gap-3 mb-5 sm:mb-6">
        <button
          onClick={() => setActiveTab('documents')}
          className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-white text-sm font-medium shadow-md shadow-emerald-500/20 transition-all hover:scale-[1.02] active:scale-[0.98]"
        >
          <UploadCloud className="w-4 h-4" />
          Upload Documents ({documents.length})
        </button>

        <button
          onClick={() => onSelectPrompt(samplePrompts[0])}
          className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-white dark:bg-slate-800 hover:bg-slate-50 dark:hover:bg-slate-700/80 border border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200 text-sm font-medium shadow-sm transition-all"
        >
          <MessageSquare className="w-4 h-4 text-emerald-500" />
          Start Chat
        </button>
      </div>

      {/* Architecture Feature Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3.5 w-full text-left mb-5 sm:mb-6">
        <div className="p-4 rounded-2xl bg-white dark:bg-slate-800/60 border border-slate-200/80 dark:border-slate-700/60 shadow-sm">
          <div className="w-8 h-8 rounded-lg bg-emerald-500/10 text-emerald-500 flex items-center justify-center mb-2.5">
            <Database className="w-4 h-4" />
          </div>
          <h3 className="text-xs font-semibold text-slate-800 dark:text-slate-200 mb-1">Local FAISS Vector DB</h3>
          <p className="text-[11px] text-slate-500 dark:text-slate-400">
            {totalChunks > 0 ? `${totalChunks} chunks indexed in local vector space.` : 'Intelligent semantic chunking with FAISS vector similarity.'}
          </p>
        </div>

        <div className="p-4 rounded-2xl bg-white dark:bg-slate-800/60 border border-slate-200/80 dark:border-slate-700/60 shadow-sm">
          <div className="w-8 h-8 rounded-lg bg-emerald-500/10 text-emerald-500 flex items-center justify-center mb-2.5">
            <Cpu className="w-4 h-4" />
          </div>
          <h3 className="text-xs font-semibold text-slate-800 dark:text-slate-200 mb-1">Sentence Transformers</h3>
          <p className="text-[11px] text-slate-500 dark:text-slate-400">
            Local 384-dim MiniLM embeddings running on your laptop CPU/GPU.
          </p>
        </div>

        <div className="p-4 rounded-2xl bg-white dark:bg-slate-800/60 border border-slate-200/80 dark:border-slate-700/60 shadow-sm">
          <div className="w-8 h-8 rounded-lg bg-emerald-500/10 text-emerald-500 flex items-center justify-center mb-2.5">
            <ShieldCheck className="w-4 h-4" />
          </div>
          <h3 className="text-xs font-semibold text-slate-800 dark:text-slate-200 mb-1">Anti-Hallucination RAG</h3>
          <p className="text-[11px] text-slate-500 dark:text-slate-400">
            Grounded strictly in retrieved document context with verified source citations.
          </p>
        </div>
      </div>

      {/* Suggested Starter Questions */}
      {documents.length > 0 && (
        <div className="w-full text-left">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2.5">
            Try asking a question:
          </h4>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {samplePrompts.map((p, idx) => (
              <button
                key={idx}
                onClick={() => onSelectPrompt(p)}
                className="p-3 rounded-xl bg-white dark:bg-slate-800/80 hover:bg-slate-50 dark:hover:bg-slate-700/90 border border-slate-200 dark:border-slate-700/70 text-xs text-slate-700 dark:text-slate-300 flex items-center justify-between group text-left transition-all"
              >
                <span className="line-clamp-2">{p}</span>
                <ArrowRight className="w-3.5 h-3.5 text-slate-400 group-hover:text-emerald-500 shrink-0 ml-2 transition-colors" />
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
