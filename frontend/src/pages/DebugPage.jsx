import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Terminal, Play, ArrowDown, Database, Cpu, FileText, CheckCircle2, AlertCircle, Clock, Sparkles } from 'lucide-react';
import { api } from '../services/api';
import { useApp } from '../context/AppContext';

export default function DebugPage() {
  const { totalChunks, settings } = useApp();
  const [query, setQuery] = useState('What are the key findings and methodology in the uploaded documents?');
  const [topK, setTopK] = useState(3);
  const [threshold, setThreshold] = useState(0.25);
  const [isLoading, setIsLoading] = useState(false);
  const [debugResult, setDebugResult] = useState(null);
  const [error, setError] = useState(null);

  const handleRunDebug = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    setIsLoading(true);
    setError(null);
    try {
      const data = await api.debugRAG({
        query: query.trim(),
        top_k: Number(topK),
        similarity_threshold: Number(threshold),
      });
      setDebugResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex-1 overflow-y-auto p-4 sm:p-8 max-w-5xl mx-auto w-full space-y-6">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2">
          <Terminal className="w-6 h-6 text-purple-500" />
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            Developer / ML Pipeline Debugger
          </h1>
          <span className="text-[10px] uppercase font-mono px-2 py-0.5 rounded-full bg-purple-500/10 text-purple-600 dark:text-purple-400 font-semibold border border-purple-500/30">
            Inspection Mode
          </span>
        </div>
        <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 mt-1">
          Inspect the full step-by-step Machine Learning and RAG pipeline: Query Tokenization → Dense Embedding Generation → FAISS Vector Similarity Search → Prompt Construction → LLM Inference.
        </p>
      </div>

      {/* Query Input Box */}
      <form onSubmit={handleRunDebug} className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
        <label className="block text-xs font-semibold text-slate-800 dark:text-slate-200">
          Enter Test Question for RAG Pipeline Inspection:
        </label>
        <div className="flex flex-col sm:flex-row gap-3">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Type a test query..."
            className="flex-1 px-4 py-2.5 rounded-xl text-xs bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:outline-none focus:border-purple-500"
          />
          <button
            type="submit"
            disabled={isLoading || !query.trim()}
            className="flex items-center justify-center gap-2 px-6 py-2.5 rounded-xl bg-purple-600 hover:bg-purple-700 text-white text-xs font-medium shadow-md shadow-purple-500/20 transition-all disabled:opacity-50 shrink-0"
          >
            {isLoading ? <Clock className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
            <span>Trace RAG Pipeline</span>
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2 border-t border-slate-100 dark:border-slate-800">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Top-K Chunks:</span>
            <input
              type="number"
              min={1}
              max={10}
              value={topK}
              onChange={(e) => setTopK(e.target.value)}
              className="w-16 px-2 py-1 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-mono"
            />
          </div>
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Min Similarity Threshold:</span>
            <input
              type="number"
              step={0.05}
              min={0.0}
              max={1.0}
              value={threshold}
              onChange={(e) => setThreshold(e.target.value)}
              className="w-20 px-2 py-1 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-mono"
            />
          </div>
        </div>
      </form>

      {error && (
        <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-600 dark:text-red-400 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Debug Trace Output */}
      {debugResult && (
        <div className="space-y-4 animate-fadeIn">
          {/* Step 1: User Query & Tokenization */}
          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-2">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-purple-600 dark:text-purple-400 flex items-center gap-1.5">
                <span className="w-5 h-5 rounded-full bg-purple-500/10 flex items-center justify-center font-mono">1</span>
                Step 1: NLP Query Preprocessing
              </span>
              <span className="font-mono text-[11px] text-slate-400">Tokens: ~{debugResult.query.split(' ').length} words</span>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-950 font-mono text-xs text-slate-800 dark:text-slate-200">
              "{debugResult.query}"
            </div>
          </div>

          <div className="flex justify-center">
            <ArrowDown className="w-4 h-4 text-purple-500 animate-bounce" />
          </div>

          {/* Step 2: Dense Embedding Vector */}
          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-2">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-purple-600 dark:text-purple-400 flex items-center gap-1.5">
                <span className="w-5 h-5 rounded-full bg-purple-500/10 flex items-center justify-center font-mono">2</span>
                Step 2: Sentence-Transformers Dense Embedding Vector
              </span>
              <span className="font-mono text-[11px] text-slate-400">
                Dimension: {debugResult.embedding_dimension} (MiniLM-L6-v2)
              </span>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-950 font-mono text-[11px] text-emerald-600 dark:text-emerald-400 overflow-x-auto">
              [{debugResult.query_embedding_sample.map((v) => v.toFixed(6)).join(', ')}, ... +{debugResult.embedding_dimension - 10} dimensions]
            </div>
          </div>

          <div className="flex justify-center">
            <ArrowDown className="w-4 h-4 text-purple-500" />
          </div>

          {/* Step 3: FAISS Vector Similarity Search */}
          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-purple-600 dark:text-purple-400 flex items-center gap-1.5">
                <span className="w-5 h-5 rounded-full bg-purple-500/10 flex items-center justify-center font-mono">3</span>
                Step 3: FAISS Inner-Product Search & Similarity Scoring
              </span>
              <span className="font-mono text-[11px] text-slate-400">
                Retrieved: {debugResult.retrieved_count} chunks
              </span>
            </div>

            {debugResult.retrieved_chunks.length === 0 ? (
              <div className="p-3 rounded-xl bg-amber-500/10 text-amber-600 text-xs">
                No chunks surpassed the cosine similarity threshold ({threshold}).
              </div>
            ) : (
              <div className="space-y-2">
                {debugResult.retrieved_chunks.map((chunk, i) => (
                  <div
                    key={i}
                    className="p-3 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 space-y-1.5 text-xs"
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <FileText className="w-3.5 h-3.5 text-emerald-500" />
                        <strong className="text-slate-800 dark:text-slate-200">{chunk.document_name}</strong>
                        {chunk.page_number && <span className="text-slate-400">(Page {chunk.page_number})</span>}
                        {chunk.section && <span className="text-slate-400">[{chunk.section}]</span>}
                      </div>
                      <span className="font-mono font-bold text-emerald-600 dark:text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full text-[11px]">
                        Cosine Sim: {chunk.similarity_score.toFixed(4)}
                      </span>
                    </div>
                    <p className="font-mono text-[11px] text-slate-600 dark:text-slate-300 line-clamp-3">
                      {chunk.raw_text}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="flex justify-center">
            <ArrowDown className="w-4 h-4 text-purple-500" />
          </div>

          {/* Step 4: Final Prompt Sent to LLM */}
          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-2">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-purple-600 dark:text-purple-400 flex items-center gap-1.5">
                <span className="w-5 h-5 rounded-full bg-purple-500/10 flex items-center justify-center font-mono">4</span>
                Step 4: Augmented Context & System Prompt Sent to LLM
              </span>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-950 font-mono text-[11px] text-slate-700 dark:text-slate-300 max-h-48 overflow-y-auto whitespace-pre-wrap">
              {debugResult.llm_prompt}
            </div>
          </div>

          <div className="flex justify-center">
            <ArrowDown className="w-4 h-4 text-purple-500" />
          </div>

          {/* Step 5: LLM Response */}
          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-emerald-500/40 space-y-2 shadow-sm">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-emerald-600 dark:text-emerald-400 flex items-center gap-1.5">
                <Sparkles className="w-4 h-4 text-emerald-500" />
                Step 5: Final Grounded LLM Response
              </span>
              <span className="font-mono text-[11px] text-slate-400 flex items-center gap-1">
                <Clock className="w-3 h-3" /> Latency: {debugResult.generation_time_ms} ms
              </span>
            </div>
            <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-950 prose dark:prose-invert max-w-none text-xs text-slate-800 dark:text-slate-200 leading-relaxed">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {debugResult.llm_response || ''}
              </ReactMarkdown>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
