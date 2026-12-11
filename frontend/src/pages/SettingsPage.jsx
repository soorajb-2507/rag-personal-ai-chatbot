import React, { useState, useEffect } from 'react';
import { Settings as SettingsIcon, Save, RefreshCw, Cpu, Database, Sliders, CheckCircle2, AlertCircle, Sun, Moon } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { useTheme } from '../context/ThemeContext';
import { api } from '../services/api';

export default function SettingsPage() {
  const { settings, refreshSettings, health, refreshHealth } = useApp();
  const { theme, toggleTheme } = useTheme();

  const [formData, setFormData] = useState({
    ollama_base_url: 'http://localhost:11434',
    ollama_model: 'llama3.2',
    top_k: 5,
    similarity_threshold: 0.30,
    chunk_size: 700,
    chunk_overlap: 120,
    max_history_messages: 10,
  });

  const [saving, setSaving] = useState(false);
  const [successMsg, setSuccessMsg] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);

  useEffect(() => {
    if (settings) {
      setFormData({
        ollama_base_url: settings.ollama_base_url || 'http://localhost:11434',
        ollama_model: settings.ollama_model || 'llama3.2',
        top_k: settings.top_k ?? 5,
        similarity_threshold: settings.similarity_threshold ?? 0.30,
        chunk_size: settings.chunk_size ?? 700,
        chunk_overlap: settings.chunk_overlap ?? 120,
        max_history_messages: settings.max_history_messages ?? 10,
      });
    }
  }, [settings]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setSuccessMsg(null);
    setErrorMsg(null);

    try {
      await api.updateSettings({
        ollama_base_url: formData.ollama_base_url,
        ollama_model: formData.ollama_model,
        top_k: Number(formData.top_k),
        similarity_threshold: Number(formData.similarity_threshold),
        chunk_size: Number(formData.chunk_size),
        chunk_overlap: Number(formData.chunk_overlap),
        max_history_messages: Number(formData.max_history_messages),
      });

      await refreshSettings();
      await refreshHealth();
      setSuccessMsg('Settings updated successfully!');
      setTimeout(() => setSuccessMsg(null), 3000);
    } catch (err) {
      setErrorMsg(`Failed to save settings: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  const availableModels = settings?.available_ollama_models || [];

  return (
    <div className="flex-1 overflow-y-auto p-4 sm:p-8 max-w-4xl mx-auto w-full space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <SettingsIcon className="w-6 h-6 text-emerald-500" />
          Application Settings
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 mt-1">
          Configure local LLM connection, Sentence Transformers hyperparameters, retrieval thresholds, and interface preferences.
        </p>
      </div>

      {successMsg && (
        <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-600 dark:text-emerald-400 text-xs flex items-center gap-2 animate-fadeIn">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {errorMsg && (
        <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-600 dark:text-red-400 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Section 1: Local LLM Configuration */}
        <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-100 dark:border-slate-800 pb-3">
            <Cpu className="w-5 h-5 text-emerald-500" />
            <h3 className="font-semibold text-sm text-slate-900 dark:text-white">
              Local LLM Configuration (Ollama)
            </h3>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                Ollama Base URL
              </label>
              <input
                type="text"
                value={formData.ollama_base_url}
                onChange={(e) => setFormData({ ...formData, ollama_base_url: e.target.value })}
                className="w-full px-3 py-2 rounded-xl text-xs bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white font-mono focus:outline-none focus:border-emerald-500"
              />
              <span className="text-[11px] text-slate-400 mt-1 block">Default: http://localhost:11434</span>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                Model Name / Tag
              </label>
              <div className="space-y-1.5">
                <input
                  type="text"
                  value={formData.ollama_model}
                  onChange={(e) => setFormData({ ...formData, ollama_model: e.target.value })}
                  placeholder="e.g. llama3.2, mistral, phi3, deepseek-r1:1.5b"
                  className="w-full px-3 py-2 rounded-xl text-xs bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white font-mono focus:outline-none focus:border-emerald-500"
                />
                {availableModels.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 items-center">
                    <span className="text-[10px] text-slate-400">Available:</span>
                    {availableModels.map((m) => (
                      <button
                        key={m}
                        type="button"
                        onClick={() => setFormData({ ...formData, ollama_model: m })}
                        className={`text-[10px] px-2 py-0.5 rounded-md font-mono transition-colors ${
                          formData.ollama_model === m
                            ? 'bg-emerald-500 text-white'
                            : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200'
                        }`}
                      >
                        {m}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* Section 2: Retrieval Hyperparameters */}
        <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-100 dark:border-slate-800 pb-3">
            <Sliders className="w-5 h-5 text-emerald-500" />
            <h3 className="font-semibold text-sm text-slate-900 dark:text-white">
              RAG & Retrieval Hyperparameters
            </h3>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {/* Top-K */}
            <div>
              <div className="flex justify-between text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                <span>Top-K Retrieval (chunks)</span>
                <span className="font-mono text-emerald-600 dark:text-emerald-400 font-bold">{formData.top_k}</span>
              </div>
              <input
                type="range"
                min={1}
                max={15}
                step={1}
                value={formData.top_k}
                onChange={(e) => setFormData({ ...formData, top_k: e.target.value })}
                className="w-full accent-emerald-500"
              />
              <span className="text-[11px] text-slate-400 block mt-1">Number of top chunks passed into context window.</span>
            </div>

            {/* Similarity Threshold */}
            <div>
              <div className="flex justify-between text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                <span>Cosine Similarity Threshold</span>
                <span className="font-mono text-emerald-600 dark:text-emerald-400 font-bold">{formData.similarity_threshold}</span>
              </div>
              <input
                type="range"
                min={0.0}
                max={0.8}
                step={0.05}
                value={formData.similarity_threshold}
                onChange={(e) => setFormData({ ...formData, similarity_threshold: e.target.value })}
                className="w-full accent-emerald-500"
              />
              <span className="text-[11px] text-slate-400 block mt-1">Filters out irrelevant documents below this similarity score.</span>
            </div>

            {/* Chunk Size */}
            <div>
              <div className="flex justify-between text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                <span>Chunk Size (words)</span>
                <span className="font-mono text-emerald-600 dark:text-emerald-400 font-bold">{formData.chunk_size}</span>
              </div>
              <input
                type="range"
                min={200}
                max={1500}
                step={50}
                value={formData.chunk_size}
                onChange={(e) => setFormData({ ...formData, chunk_size: e.target.value })}
                className="w-full accent-emerald-500"
              />
              <span className="text-[11px] text-slate-400 block mt-1">Target size for newly uploaded document chunks.</span>
            </div>

            {/* Chunk Overlap */}
            <div>
              <div className="flex justify-between text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                <span>Chunk Overlap (words)</span>
                <span className="font-mono text-emerald-600 dark:text-emerald-400 font-bold">{formData.chunk_overlap}</span>
              </div>
              <input
                type="range"
                min={0}
                max={300}
                step={10}
                value={formData.chunk_overlap}
                onChange={(e) => setFormData({ ...formData, chunk_overlap: e.target.value })}
                className="w-full accent-emerald-500"
              />
              <span className="text-[11px] text-slate-400 block mt-1">Preserves context across chunk boundaries.</span>
            </div>

            {/* Max History Messages */}
            <div>
              <div className="flex justify-between text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                <span>Max Conversation History</span>
                <span className="font-mono text-emerald-600 dark:text-emerald-400 font-bold">{formData.max_history_messages}</span>
              </div>
              <input
                type="range"
                min={2}
                max={20}
                step={2}
                value={formData.max_history_messages}
                onChange={(e) => setFormData({ ...formData, max_history_messages: e.target.value })}
                className="w-full accent-emerald-500"
              />
              <span className="text-[11px] text-slate-400 block mt-1">Number of past message turns sent to LLM.</span>
            </div>
          </div>
        </div>

        {/* Section 3: Embeddings & UI Theme */}
        <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-100 dark:border-slate-800 pb-3">
            <Database className="w-5 h-5 text-emerald-500" />
            <h3 className="font-semibold text-sm text-slate-900 dark:text-white">
              Embedding Model & Theme Preferences
            </h3>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                Sentence Transformer Model
              </label>
              <input
                type="text"
                disabled
                value={settings?.embedding_model || 'sentence-transformers/all-MiniLM-L6-v2'}
                className="w-full px-3 py-2 rounded-xl text-xs bg-slate-100 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700 text-slate-500 font-mono cursor-not-allowed"
              />
              <span className="text-[11px] text-slate-400 mt-1 block">Local 384-dim dense vector encoder (MiniLM-L6-v2).</span>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                Interface Color Theme
              </label>
              <button
                type="button"
                onClick={toggleTheme}
                className="w-full flex items-center justify-between px-4 py-2 rounded-xl text-xs bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-700/80 transition-colors"
              >
                <span>{theme === 'dark' ? 'Dark Theme Active' : 'Light Theme Active'}</span>
                {theme === 'dark' ? <Moon className="w-4 h-4 text-emerald-400" /> : <Sun className="w-4 h-4 text-amber-500" />}
              </button>
              <span className="text-[11px] text-slate-400 mt-1 block">Switch between light and dark modes.</span>
            </div>
          </div>
        </div>

        {/* Submit Button & Inline Save Feedback */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-end gap-3 pt-2">
          {successMsg && (
            <div role="status" className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-600 dark:text-emerald-400 text-xs animate-fadeIn">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>{successMsg}</span>
            </div>
          )}
          {errorMsg && (
            <div role="alert" className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-red-500/10 border border-red-500/30 text-red-600 dark:text-red-400 text-xs">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}
          <button
            type="submit"
            disabled={saving}
            className="flex items-center justify-center gap-2 px-6 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-600 active:scale-[0.98] text-white text-xs font-medium shadow-md shadow-emerald-500/20 transition-all disabled:opacity-50"
          >
            {saving ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
            <span>Save Configuration</span>
          </button>
        </div>
      </form>
    </div>
  );
}
