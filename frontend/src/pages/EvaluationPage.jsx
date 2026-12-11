import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { BarChart3, Play, Plus, Trash2, CheckCircle2, AlertCircle, Clock, FileText, Award } from 'lucide-react';
import { api } from '../services/api';
import { useApp } from '../context/AppContext';

export default function EvaluationPage() {
  const { documents, settings } = useApp();

  const [testCases, setTestCases] = useState([
    {
      question: 'What is the main topic of the uploaded document?',
      expected_doc_names: documents.length > 0 ? [documents[0].filename] : ['document.pdf'],
      expected_keywords: ['introduction', 'overview', 'methodology'],
    },
    {
      question: 'What are the main results or experimental findings?',
      expected_doc_names: documents.length > 0 ? [documents[0].filename] : ['document.pdf'],
      expected_keywords: ['results', 'accuracy', 'performance', 'findings'],
    }
  ]);

  const [topK, setTopK] = useState(5);
  const [isEvaluating, setIsEvaluating] = useState(false);
  const [evalResults, setEvalResults] = useState(null);
  const [error, setError] = useState(null);

  const handleAddTestCase = () => {
    setTestCases([
      ...testCases,
      {
        question: '',
        expected_doc_names: documents.length > 0 ? [documents[0].filename] : [],
        expected_keywords: [],
      }
    ]);
  };

  const handleRemoveTestCase = (index) => {
    setTestCases(testCases.filter((_, i) => i !== index));
  };

  const handleTestCaseChange = (index, field, value) => {
    const updated = [...testCases];
    if (field === 'expected_doc_names' || field === 'expected_keywords') {
      updated[index][field] = value.split(',').map((s) => s.trim()).filter(Boolean);
    } else {
      updated[index][field] = value;
    }
    setTestCases(updated);
  };

  const handleRunEvaluation = async (e) => {
    e.preventDefault();
    const validCases = testCases.filter((tc) => tc.question.trim().length > 0);
    if (validCases.length === 0) {
      setError('Please add at least one test question with valid text.');
      return;
    }

    setIsEvaluating(true);
    setError(null);
    try {
      const data = await api.evaluateRAG({
        test_cases: validCases,
        top_k: Number(topK),
      });
      setEvalResults(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setIsEvaluating(false);
    }
  };

  return (
    <div className="flex-1 overflow-y-auto p-4 sm:p-8 max-w-5xl mx-auto w-full space-y-6">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2">
          <BarChart3 className="w-6 h-6 text-blue-500" />
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            RAG Information Retrieval Evaluation
          </h1>
          <span className="text-[10px] uppercase font-mono px-2 py-0.5 rounded-full bg-blue-500/10 text-blue-600 dark:text-blue-400 font-semibold border border-blue-500/30">
            IR Metrics
          </span>
        </div>
        <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 mt-1">
          Evaluate retrieval quality, ranking performance, and precision across test benchmark queries against your personal knowledge base.
        </p>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-600 dark:text-red-400 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Aggregate Score Cards */}
      {evalResults && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 animate-fadeIn">
          {/* Mean Precision@K */}
          <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-center gap-4">
            <div className="w-12 h-12 rounded-xl bg-emerald-500/10 text-emerald-500 flex items-center justify-center font-bold text-lg font-mono">
              P@{topK}
            </div>
            <div>
              <span className="text-xs text-slate-400 font-medium">Mean Precision@{topK}</span>
              <div className="text-2xl font-bold font-mono text-emerald-600 dark:text-emerald-400">
                {(evalResults.mean_precision_at_k * 100).toFixed(1)}%
              </div>
            </div>
          </div>

          {/* Mean Recall@K */}
          <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-center gap-4">
            <div className="w-12 h-12 rounded-xl bg-blue-500/10 text-blue-500 flex items-center justify-center font-bold text-lg font-mono">
              R@{topK}
            </div>
            <div>
              <span className="text-xs text-slate-400 font-medium">Mean Recall@{topK}</span>
              <div className="text-2xl font-bold font-mono text-blue-600 dark:text-blue-400">
                {(evalResults.mean_recall_at_k * 100).toFixed(1)}%
              </div>
            </div>
          </div>

          {/* Mean Reciprocal Rank (MRR) */}
          <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-center gap-4">
            <div className="w-12 h-12 rounded-xl bg-purple-500/10 text-purple-500 flex items-center justify-center font-bold text-lg font-mono">
              MRR
            </div>
            <div>
              <span className="text-xs text-slate-400 font-medium">Mean Reciprocal Rank</span>
              <div className="text-2xl font-bold font-mono text-purple-600 dark:text-purple-400">
                {evalResults.mean_reciprocal_rank.toFixed(3)}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Test Cases Form */}
      <form onSubmit={handleRunEvaluation} className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
          <h3 className="font-semibold text-sm text-slate-900 dark:text-white">
            Benchmark Test Cases ({testCases.length})
          </h3>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleAddTestCase}
              className="flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 text-slate-700 dark:text-slate-300 transition-colors"
            >
              <Plus className="w-3.5 h-3.5" /> Add Query
            </button>
          </div>
        </div>

        <div className="space-y-3">
          {testCases.map((tc, idx) => (
            <div
              key={idx}
              className="p-4 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 space-y-3 text-xs"
            >
              <div className="flex items-center justify-between">
                <span className="font-semibold text-slate-700 dark:text-slate-300 font-mono">
                  Test Case #{idx + 1}
                </span>
                {testCases.length > 1 && (
                  <button
                    type="button"
                    onClick={() => handleRemoveTestCase(idx)}
                    aria-label={`Remove test case ${idx + 1}`}
                    className="text-slate-400 hover:text-red-500 transition-colors"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>

              <div>
                <label className="block text-[11px] font-medium text-slate-500 mb-1">
                  Query / Question:
                </label>
                <input
                  type="text"
                  value={tc.question}
                  onChange={(e) => handleTestCaseChange(idx, 'question', e.target.value)}
                  placeholder="e.g. What is the proposed system design?"
                  className="w-full px-3 py-2 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:outline-none focus:border-blue-500"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] font-medium text-slate-500 mb-1">
                    Expected Source Files (comma separated):
                  </label>
                  <input
                    type="text"
                    value={tc.expected_doc_names.join(', ')}
                    onChange={(e) => handleTestCaseChange(idx, 'expected_doc_names', e.target.value)}
                    placeholder="e.g. report.pdf, notes.docx"
                    className="w-full px-3 py-1.5 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 font-mono text-[11px]"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-medium text-slate-500 mb-1">
                    Expected Keywords (optional):
                  </label>
                  <input
                    type="text"
                    value={tc.expected_keywords.join(', ')}
                    onChange={(e) => handleTestCaseChange(idx, 'expected_keywords', e.target.value)}
                    placeholder="e.g. neural network, accuracy, FAISS"
                    className="w-full px-3 py-1.5 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 font-mono text-[11px]"
                  />
                </div>
              </div>
            </div>
          ))}
        </div>

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <span>Evaluation Top-K:</span>
            <input
              type="number"
              min={1}
              max={15}
              value={topK}
              onChange={(e) => setTopK(e.target.value)}
              className="w-16 px-2 py-1 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 font-mono text-xs"
            />
          </div>

          <button
            type="submit"
            disabled={isEvaluating}
            className="flex items-center justify-center gap-2 px-6 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium shadow-md shadow-blue-500/20 transition-all disabled:opacity-50"
          >
            {isEvaluating ? <Clock className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
            <span>Execute RAG Evaluation</span>
          </button>
        </div>
      </form>

      {/* Individual Results Details */}
      {evalResults && (
        <div className="space-y-4">
          <h3 className="font-semibold text-sm text-slate-900 dark:text-white">
            Individual Query Evaluation Results
          </h3>
          <div className="space-y-3">
            {evalResults.results.map((res, i) => (
              <div
                key={i}
                className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3 text-xs shadow-sm"
              >
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-100 dark:border-slate-800 pb-2">
                  <span className="font-semibold text-slate-800 dark:text-slate-200">
                    "{res.question}"
                  </span>
                  <div className="flex items-center gap-2">
                    <span className="px-2 py-0.5 rounded-md bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 font-mono">
                      P@{topK}: {(res.precision_at_k * 100).toFixed(0)}%
                    </span>
                    <span className="px-2 py-0.5 rounded-md bg-blue-500/10 text-blue-600 dark:text-blue-400 font-mono">
                      R@{topK}: {(res.recall_at_k * 100).toFixed(0)}%
                    </span>
                    <span className="px-2 py-0.5 rounded-md bg-purple-500/10 text-purple-600 dark:text-purple-400 font-mono">
                      RR: {res.reciprocal_rank.toFixed(2)}
                    </span>
                  </div>
                </div>

                <div className="text-[11px] text-slate-500">
                  <strong>Retrieved Sources ({res.retrieved_chunks_count}):</strong>{' '}
                  {res.retrieved_docs.length > 0 ? res.retrieved_docs.join(', ') : 'None'}
                </div>

                {res.sample_answer && (
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-[11px] text-slate-700 dark:text-slate-300 leading-relaxed">
                    <strong className="block mb-1">Generated Answer:</strong>
                    <div className="prose dark:prose-invert max-w-none text-[11px]">
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                        {res.sample_answer}
                      </ReactMarkdown>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
