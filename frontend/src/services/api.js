const API_BASE = '/api';

async function handleResponse(response) {
  if (!response.ok) {
    let errorDetail = 'Network response was not ok';
    try {
      const errJson = await response.json();
      errorDetail = errJson.detail || errJson.message || errorDetail;
    } catch {
      errorDetail = response.statusText || errorDetail;
    }
    throw new Error(errorDetail);
  }
  return response.json();
}

export const api = {
  // Health
  async getHealth() {
    const res = await fetch(`${API_BASE}/health`);
    return handleResponse(res);
  },

  // Documents
  async getDocuments() {
    const res = await fetch(`${API_BASE}/documents`);
    return handleResponse(res);
  },

  async uploadDocument(file) {
    const formData = new FormData();
    formData.append('file', file);
    const res = await fetch(`${API_BASE}/documents/upload`, {
      method: 'POST',
      body: formData,
    });
    return handleResponse(res);
  },

  async getDocument(docId) {
    const res = await fetch(`${API_BASE}/documents/${docId}`);
    return handleResponse(res);
  },

  async getDocumentChunks(docId) {
    const res = await fetch(`${API_BASE}/documents/${docId}/chunks`);
    return handleResponse(res);
  },

  async deleteDocument(docId) {
    const res = await fetch(`${API_BASE}/documents/${docId}`, {
      method: 'DELETE',
    });
    return handleResponse(res);
  },

  // Conversations
  async getConversations() {
    const res = await fetch(`${API_BASE}/conversations`);
    return handleResponse(res);
  },

  async createConversation(title = 'New Conversation') {
    const res = await fetch(`${API_BASE}/conversations`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title }),
    });
    return handleResponse(res);
  },

  async getConversation(convId) {
    const res = await fetch(`${API_BASE}/conversations/${convId}`);
    return handleResponse(res);
  },

  async updateConversation(convId, title) {
    const res = await fetch(`${API_BASE}/conversations/${convId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title }),
    });
    return handleResponse(res);
  },

  async deleteConversation(convId) {
    const res = await fetch(`${API_BASE}/conversations/${convId}`, {
      method: 'DELETE',
    });
    return handleResponse(res);
  },

  async clearConversationMessages(convId) {
    const res = await fetch(`${API_BASE}/conversations/${convId}/clear`, {
      method: 'POST',
    });
    return handleResponse(res);
  },

  // Synchronous Chat
  async sendChatMessageSync(data) {
    const res = await fetch(`${API_BASE}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ...data, stream: false }),
    });
    return handleResponse(res);
  },

  // Settings
  async getSettings() {
    const res = await fetch(`${API_BASE}/settings`);
    return handleResponse(res);
  },

  async updateSettings(settingsData) {
    const res = await fetch(`${API_BASE}/settings`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(settingsData),
    });
    return handleResponse(res);
  },

  // RAG Debug & Evaluation
  async debugRAG(data) {
    const res = await fetch(`${API_BASE}/rag/debug`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse(res);
  },

  async evaluateRAG(data) {
    const res = await fetch(`${API_BASE}/rag/evaluate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse(res);
  },
};
