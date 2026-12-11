/**
 * SSE Stream Client for RAG Responses using fetch ReadableStream
 */
export async function streamChatResponse({
  message,
  conversationId = null,
  topK = null,
  similarityThreshold = null,
  useRag = true,
  regenerate = false,
  onStart = () => {},
  onMeta = () => {},
  onToken = () => {},
  onDone = () => {},
  onError = () => {},
  signal = null
}) {
  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'text/event-stream',
      },
      body: JSON.stringify({
        message,
        conversation_id: conversationId,
        top_k: topK,
        similarity_threshold: similarityThreshold,
        use_rag: useRag,
        regenerate,
        stream: true
      }),
      signal
    });

    if (!response.ok) {
      let errText = 'Failed to generate response';
      try {
        const errJson = await response.json();
        errText = errJson.detail || errJson.message || errText;
      } catch {
        errText = response.statusText || errText;
      }
      throw new Error(errText);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n\n');
      buffer = lines.pop() || ''; // Keep incomplete trailing fragment

      for (const line of lines) {
        const trimmed = line.trim();
        if (trimmed.startsWith('data: ')) {
          const jsonStr = trimmed.slice(6).trim();
          if (!jsonStr) continue;

          try {
            const data = JSON.parse(jsonStr);
            if (data.event === 'start') {
              onStart(data);
            } else if (data.event === 'meta') {
              onMeta(data);
            } else if (data.event === 'token') {
              onToken(data.token);
            } else if (data.event === 'done') {
              onDone(data);
            } else if (data.event === 'error') {
              onError(new Error(data.message || 'Stream error'));
            }
          } catch (jsonErr) {
            console.warn('Error parsing SSE json chunk:', jsonErr, jsonStr);
          }
        }
      }
    }

    // Process any remaining buffer
    if (buffer.trim().startsWith('data: ')) {
      try {
        const data = JSON.parse(buffer.trim().slice(6).trim());
        if (data.event === 'done') onDone(data);
      } catch {}
    }

  } catch (err) {
    if (err.name === 'AbortError') {
      console.log('Stream aborted by user.');
      onDone({ aborted: true });
    } else {
      console.error('SSE streaming error:', err);
      onError(err);
    }
  }
}
