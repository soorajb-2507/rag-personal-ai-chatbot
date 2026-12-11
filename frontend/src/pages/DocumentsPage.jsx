import React, { useState, useRef } from 'react';
import {
  UploadCloud,
  FileText,
  Trash2,
  Eye,
  AlertCircle,
  CheckCircle2,
  Clock,
  Database,
  Layers,
  X,
  FileSpreadsheet,
  Presentation,
  FileCode,
  Search
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';

export default function DocumentsPage() {
  const { documents, refreshDocuments, totalChunks, isLoadingDocs } = useApp();
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadError, setUploadError] = useState(null);
  const [uploadSuccess, setUploadSuccess] = useState(null);
  const [selectedDocChunks, setSelectedDocChunks] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const fileInputRef = useRef(null);

  const allowedExts = ['.pdf', '.docx', '.txt', '.pptx', '.xlsx', '.csv'];

  const getFileIcon = (fileType) => {
    const ft = (fileType || '').toUpperCase();
    if (ft.includes('XLS') || ft.includes('CSV')) {
      return <FileSpreadsheet className="w-5 h-5 text-emerald-500" />;
    }
    if (ft.includes('PPT')) {
      return <Presentation className="w-5 h-5 text-orange-500" />;
    }
    return <FileText className="w-5 h-5 text-blue-500" />;
  };

  const handleFileUpload = async (files) => {
    if (!files || files.length === 0) return;
    setIsUploading(true);
    setUploadError(null);
    setUploadSuccess(null);

    let successCount = 0;
    let errors = [];

    for (let i = 0; i < files.length; i++) {
      const file = files[i];
      const ext = '.' + file.name.split('.').pop().toLowerCase();
      if (!allowedExts.includes(ext)) {
        errors.push(`'${file.name}': Unsupported format (${ext})`);
        continue;
      }

      try {
        await api.uploadDocument(file);
        successCount++;
      } catch (err) {
        errors.push(`'${file.name}': ${err.message}`);
      }
    }

    setIsUploading(false);
    await refreshDocuments();

    if (errors.length > 0) {
      setUploadError(errors.join(', '));
    }
    if (successCount > 0) {
      setUploadSuccess(`Successfully ingested ${successCount} document(s) into FAISS.`);
      setTimeout(() => setUploadSuccess(null), 4000);
    }
  };

  const handleDelete = async (docId, filename) => {
    if (!window.confirm(`Are you sure you want to delete '${filename}'? All associated vectors will be removed.`)) {
      return;
    }
    try {
      await api.deleteDocument(docId);
      await refreshDocuments();
    } catch (err) {
      setUploadError(`Failed to delete document: ${err.message}`);
    }
  };

  const handleViewChunks = async (doc) => {
    try {
      const chunks = await api.getDocumentChunks(doc.id);
      setSelectedDocChunks({ doc, chunks });
    } catch (err) {
      setUploadError(`Failed to fetch chunks: ${err.message}`);
    }
  };

  const filteredDocs = documents.filter((d) =>
    d.filename.toLowerCase().includes(searchTerm.toLowerCase()) ||
    d.file_type.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="flex-1 overflow-y-auto p-4 sm:p-8 max-w-6xl mx-auto w-full space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Database className="w-6 h-6 text-emerald-500" />
            Knowledge Base Documents
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 mt-1">
            Upload local documents to be extracted, chunked, embedded with Sentence-Transformers, and indexed in FAISS.
          </p>
        </div>

        {/* Stats Pills */}
        <div className="flex items-center gap-3">
          <div className="px-3.5 py-1.5 rounded-xl bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs">
            <span className="text-slate-400">Total Docs:</span>{' '}
            <strong className="text-slate-900 dark:text-white font-mono">{documents.length}</strong>
          </div>
          <div className="px-3.5 py-1.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-xs text-emerald-600 dark:text-emerald-400">
            <span>FAISS Vectors:</span>{' '}
            <strong className="font-mono">{totalChunks}</strong>
          </div>
        </div>
      </div>

      {/* Notifications */}
      {uploadError && (
        <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-600 dark:text-red-400 text-xs flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{uploadError}</span>
          </div>
          <button onClick={() => setUploadError(null)} aria-label="Dismiss error message">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {uploadSuccess && (
        <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-600 dark:text-emerald-400 text-xs flex items-center gap-2 animate-fadeIn">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{uploadSuccess}</span>
        </div>
      )}

      {/* Drag & Drop Upload Zone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setIsDragging(false);
          handleFileUpload(e.dataTransfer.files);
        }}
        onClick={() => fileInputRef.current?.click()}
        className={`border-2 border-dashed rounded-2xl p-8 text-center cursor-pointer transition-all ${
          isDragging
            ? 'border-emerald-500 bg-emerald-500/5 dark:bg-emerald-500/10 scale-[1.01]'
            : 'border-slate-300 dark:border-slate-700 hover:border-emerald-500 dark:hover:border-emerald-500 bg-white dark:bg-slate-900/50'
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.docx,.txt,.pptx,.xlsx,.csv"
          className="hidden"
          onChange={(e) => handleFileUpload(e.target.files)}
        />

        <div className="flex flex-col items-center">
          <div className="w-12 h-12 rounded-2xl bg-emerald-500/10 text-emerald-500 flex items-center justify-center mb-3">
            <UploadCloud className={`w-6 h-6 ${isUploading ? 'animate-bounce' : ''}`} />
          </div>
          <h3 className="font-semibold text-sm text-slate-800 dark:text-slate-200">
            {isUploading ? 'Processing & Indexing In FAISS...' : 'Click or Drag & Drop Documents Here'}
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 max-w-sm">
            Supported formats: PDF, DOCX, TXT, PPTX, XLSX, CSV (Max 50MB per file)
          </p>
          <div className="mt-4 flex items-center gap-2">
            <span className="text-[11px] font-medium px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700">
              PDF • DOCX • TXT • PPTX • XLSX • CSV
            </span>
          </div>
        </div>
      </div>

      {/* Search & Document List */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl overflow-hidden shadow-sm">
        {/* Table Header Controls */}
        <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-slate-50/50 dark:bg-slate-800/30">
          <div className="relative flex-1 max-w-xs">
            <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
            <input
              type="text"
              placeholder="Search uploaded files..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-9 pr-3 py-1.5 rounded-xl text-xs bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200 placeholder:text-slate-400 focus:outline-none focus:border-emerald-500"
            />
          </div>
          <span className="text-xs text-slate-400">
            Showing {filteredDocs.length} of {documents.length} files
          </span>
        </div>

        {/* Documents Table */}
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 dark:bg-slate-800/60 text-slate-500 dark:text-slate-400 font-semibold uppercase tracking-wider text-[10px] border-b border-slate-200 dark:border-slate-800">
              <tr>
                <th className="py-3 px-4">Document</th>
                <th className="py-3 px-3">Type</th>
                <th className="py-3 px-3 hidden md:table-cell">Size</th>
                <th className="py-3 px-3">Chunks</th>
                <th className="py-3 px-3">Status</th>
                <th className="py-3 px-3 hidden lg:table-cell">Uploaded</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80 text-slate-700 dark:text-slate-300">
              {filteredDocs.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">
                    {isLoadingDocs ? 'Loading documents...' : 'No documents uploaded yet.'}
                  </td>
                </tr>
              ) : (
                filteredDocs.map((doc) => (
                  <tr
                    key={doc.id}
                    className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40 transition-colors"
                  >
                    <td className="py-3.5 px-4 font-medium text-slate-900 dark:text-white flex items-center gap-2.5 min-w-[140px]">
                      {getFileIcon(doc.file_type)}
                      <span className="truncate max-w-[160px] sm:max-w-[220px]" title={doc.filename}>
                        {doc.filename}
                      </span>
                    </td>
                    <td className="py-3.5 px-3">
                      <span className="px-2 py-0.5 rounded font-mono text-[10px] font-semibold bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                        {doc.file_type}
                      </span>
                    </td>
                    <td className="py-3.5 px-3 text-slate-500 font-mono text-[11px] hidden md:table-cell">
                      {(doc.file_size_bytes / 1024).toFixed(1)} KB
                    </td>
                    <td className="py-3.5 px-3 font-mono font-medium text-emerald-600 dark:text-emerald-400">
                      {doc.chunk_count}
                    </td>
                    <td className="py-3.5 px-3">
                      {doc.status === 'ready' ? (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-emerald-500/10 text-emerald-600 dark:text-emerald-400">
                          <CheckCircle2 className="w-3 h-3" /> Ready
                        </span>
                      ) : doc.status === 'processing' ? (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-amber-500/10 text-amber-600 dark:text-amber-400">
                          <Clock className="w-3 h-3 animate-spin" /> Processing
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-red-500/10 text-red-600 dark:text-red-400" title={doc.error_message}>
                          <AlertCircle className="w-3 h-3" /> Error
                        </span>
                      )}
                    </td>
                    <td className="py-3.5 px-3 text-slate-400 text-[11px] hidden lg:table-cell">
                      {new Date(doc.upload_date).toLocaleDateString()}
                    </td>
                    <td className="py-3.5 px-4 text-right space-x-1 whitespace-nowrap">
                      <button
                        onClick={() => handleViewChunks(doc)}
                        className="p-1.5 rounded-lg text-slate-400 hover:text-emerald-500 hover:bg-emerald-500/10 transition-colors"
                        title="Inspect Chunks"
                        aria-label={`Inspect chunks for ${doc.filename}`}
                      >
                        <Eye className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => handleDelete(doc.id, doc.filename)}
                        className="p-1.5 rounded-lg text-slate-400 hover:text-red-500 hover:bg-red-500/10 transition-colors"
                        title="Delete Document"
                        aria-label={`Delete ${doc.filename}`}
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Chunk Inspector Modal */}
      {selectedDocChunks && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm animate-fadeIn">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl max-w-3xl w-full shadow-2xl overflow-hidden flex flex-col max-h-[85vh] animate-scaleUp">
            <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between bg-slate-50 dark:bg-slate-800/50">
              <div className="flex items-center gap-2">
                <Layers className="w-5 h-5 text-emerald-500" />
                <div>
                  <h3 className="font-semibold text-sm text-slate-900 dark:text-white">
                    Chunk Inspector: {selectedDocChunks.doc.filename}
                  </h3>
                  <p className="text-xs text-slate-400">
                    {selectedDocChunks.chunks.length} total semantic chunks stored in FAISS
                  </p>
                </div>
              </div>
              <button
                onClick={() => setSelectedDocChunks(null)}
                aria-label="Close chunk inspector"
                className="p-1.5 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 rounded-lg hover:bg-slate-200 dark:hover:bg-slate-800"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="p-4 overflow-y-auto space-y-3 divide-y divide-slate-100 dark:divide-slate-800">
              {selectedDocChunks.chunks.map((chunk, idx) => (
                <div key={chunk.id || idx} className="pt-3 first:pt-0 space-y-1.5 text-xs">
                  <div className="flex items-center justify-between text-slate-400">
                    <div className="flex items-center gap-2">
                      <span className="font-mono font-semibold text-emerald-600 dark:text-emerald-400">
                        Chunk #{chunk.chunk_index + 1}
                      </span>
                      {chunk.page_number && <span>• Page {chunk.page_number}</span>}
                      {chunk.section && <span className="truncate max-w-[200px]">• {chunk.section}</span>}
                    </div>
                    <span className="font-mono text-[11px]">{chunk.word_count} words</span>
                  </div>
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 font-mono text-[11px] text-slate-700 dark:text-slate-300 leading-relaxed select-text whitespace-pre-wrap">
                    {chunk.chunk_text}
                  </div>
                </div>
              ))}
            </div>

            <div className="p-3 border-t border-slate-200 dark:border-slate-800 flex justify-end bg-slate-50 dark:bg-slate-800/30">
              <button
                onClick={() => setSelectedDocChunks(null)}
                className="px-4 py-1.5 rounded-xl text-xs font-medium bg-slate-200 hover:bg-slate-300 dark:bg-slate-700 dark:hover:bg-slate-600 transition-colors"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
