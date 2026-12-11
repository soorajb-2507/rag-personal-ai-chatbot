import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeHighlight from 'rehype-highlight';
import { User, Bot, Copy, Check, RefreshCw, FileText, Clock, ExternalLink } from 'lucide-react';
import SourceCard from './SourceCard';

export default function MessageItem({ message, onRegenerate, isLast = false, isGenerating = false }) {
  const [copied, setCopied] = useState(false);
  const [activeSource, setActiveSource] = useState(null);
  const isUser = message.role === 'user';

  const copyToClipboard = () => {
    navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const sources = message.sources || [];
  const duration = message.metrics?.duration_seconds || message.duration_seconds;

  return (
    <>
      <div className={`py-5 transition-colors ${isUser ? 'bg-transparent' : 'bg-slate-100/60 dark:bg-slate-800/30 border-y border-slate-200/50 dark:border-slate-800/40'}`}>
        <div className="max-w-3xl mx-auto px-4 flex items-start gap-4">
          {/* Avatar Icon */}
          <div className={`w-8 h-8 rounded-xl flex items-center justify-center shrink-0 shadow-sm ${
            isUser
              ? 'bg-slate-200 dark:bg-slate-700 text-slate-700 dark:text-slate-200'
              : 'bg-emerald-500/10 dark:bg-emerald-500/20 text-emerald-600 dark:text-emerald-400 border border-emerald-500/30'
          }`}>
            {isUser ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
          </div>

          {/* Content Body */}
          <div className="flex-1 min-w-0 space-y-2">
            {/* Header info */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="text-xs font-semibold text-slate-800 dark:text-slate-200">
                  {isUser ? 'You' : 'Personal AI'}
                </span>
                {duration && !isUser && (
                  <span className="flex items-center gap-1 text-[11px] text-slate-400">
                    <Clock className="w-3 h-3" /> {duration}s
                  </span>
                )}
              </div>

              {/* Action Buttons */}
              <div className="flex items-center gap-1">
                <button
                  onClick={copyToClipboard}
                  title="Copy message"
                  aria-label="Copy message"
                  className="p-1 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-200 dark:hover:bg-slate-700/50 transition-colors text-xs flex items-center gap-1"
                >
                  {copied ? <Check className="w-3.5 h-3.5 text-emerald-500" /> : <Copy className="w-3.5 h-3.5" />}
                </button>

                {!isUser && isLast && onRegenerate && !isGenerating && (
                  <button
                    onClick={onRegenerate}
                    title="Regenerate response"
                    aria-label="Regenerate response"
                    className="p-1 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-200 dark:hover:bg-slate-700/50 transition-colors text-xs"
                  >
                    <RefreshCw className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            </div>

            {/* Message Text with Markdown */}
            <div className="prose dark:prose-invert max-w-none text-sm text-slate-800 dark:text-slate-200 leading-relaxed break-words">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                rehypePlugins={[rehypeHighlight]}
                components={{
                  code({ node, inline, className, children, ...props }) {
                    const match = /language-(\w+)/.exec(className || '');
                    if (!inline && match) {
                      return (
                        <div className="relative group my-3 rounded-xl overflow-hidden border border-slate-700 bg-slate-950">
                          <div className="flex items-center justify-between px-3.5 py-1.5 bg-slate-900 text-slate-400 text-xs font-mono border-b border-slate-800">
                            <span>{match[1]}</span>
                            <button
                              onClick={() => navigator.clipboard.writeText(String(children).replace(/\n$/, ''))}
                              className="hover:text-slate-200 flex items-center gap-1"
                            >
                              <Copy className="w-3 h-3" /> Copy
                            </button>
                          </div>
                          <pre className="p-3 text-xs overflow-x-auto text-slate-100 font-mono">
                            <code className={className} {...props}>{children}</code>
                          </pre>
                        </div>
                      );
                    }
                    return (
                      <code className="bg-slate-200 dark:bg-slate-800 px-1.5 py-0.5 rounded text-emerald-600 dark:text-emerald-400 font-mono text-xs" {...props}>
                        {children}
                      </code>
                    );
                  }
                }}
              >
                {message.content}
              </ReactMarkdown>
            </div>

            {/* Source Citations Section */}
            {!isUser && sources.length > 0 && (
              <div className="pt-3 mt-3 border-t border-slate-200/60 dark:border-slate-800/60">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5 mb-2">
                  <FileText className="w-3.5 h-3.5 text-emerald-500" />
                  Sources ({sources.length}):
                </div>
                <div className="flex flex-wrap gap-2">
                  {sources.map((src, sIdx) => {
                    const scorePct = Math.round((src.similarity_score || 0) * 100);
                    return (
                      <button
                        key={sIdx}
                        onClick={() => setActiveSource(src)}
                        className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700/80 hover:border-emerald-500 dark:hover:border-emerald-500 shadow-sm transition-all text-slate-700 dark:text-slate-300 hover:text-emerald-600 dark:hover:text-emerald-400 group"
                      >
                        <FileText className="w-3 h-3 text-slate-400 group-hover:text-emerald-500" />
                        <span className="font-medium truncate max-w-[160px]">{src.document_name}</span>
                        {src.page_number && (
                          <span className="text-[10px] text-slate-400">p.{src.page_number}</span>
                        )}
                        <span className="text-[10px] px-1.5 py-0.2 rounded-full bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 font-mono">
                          {scorePct}%
                        </span>
                      </button>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Source Detail Modal */}
      {activeSource && (
        <SourceCard source={activeSource} onClose={() => setActiveSource(null)} />
      )}
    </>
  );
}
