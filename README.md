# 🤖 Personal AI — Local RAG Knowledge Assistant

> **Production-Quality Retrieval-Augmented Generation (RAG) AI Assistant running locally on your laptop.**
> 100% Private • Zero Cloud API Keys Required • Built with Python, Machine Learning & React.

---

## 🌟 Project Overview

**Personal AI** is a complete, local-first artificial intelligence assistant that lets you upload your own documents (**PDF, DOCX, TXT, PPTX, XLSX, CSV**) and ask questions about their contents. Rather than blindly passing raw prompts to an LLM, the system implements a modern **Retrieval-Augmented Generation (RAG)** pipeline powered by **NLP text preprocessing**, **Sentence-Transformers dense embeddings**, and **FAISS vector similarity search**.

### 💡 Key Highlights
- **100% Local & Private**: No data leaves your machine. No OpenAI or cloud API keys required.
- **Local Dense Embeddings**: Generates 384-dimensional semantic embeddings using `sentence-transformers/all-MiniLM-L6-v2`.
- **High-Performance Vector DB**: Uses Facebook AI Similarity Search (**FAISS**) with L2-normalized Inner Product for exact Cosine Similarity.
- **Intelligent Semantic Chunking**: Paragraph-aware, heading-preserving sliding window chunker with configurable word counts and overlaps.
- **Strict Anti-Hallucination Guardrails**: Prompts designed to strictly prevent hallucinated answers and clearly report insufficient context.
- **Interactive Source Citations**: Every answer displays clickable source references with document name, page numbers, sections, and similarity scores.
- **Conversational Memory**: Multi-turn context retention with configurable history windows.
- **Streaming Responses**: Real-time token streaming via Server-Sent Events (SSE).
- **Developer Debug Mode**: Step-by-step pipeline inspection (Query → Dense Vector → FAISS Search → Cosine Scores → Augmented Context → LLM Output) designed for viva and project presentations.
- **RAG Evaluation Engine**: Built-in Information Retrieval benchmarking calculating **Precision@K**, **Recall@K**, and **Mean Reciprocal Rank (MRR)**.
- **Graceful Zero-Crash Fallback**: If Ollama is offline, the app seamlessly provides extractive knowledge summaries with citations without crashing.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    subgraph INGESTION["📄 Document Ingestion Pipeline"]
        A[User Uploads File\nPDF / DOCX / TXT / PPTX / XLSX / CSV] --> B[Document Loader & Text Extraction]
        B --> C[Text Normalization & Cleaning]
        C --> D[Intelligent Semantic Chunker\nHeading & Paragraph Aware + Overlap]
        D --> E[Sentence-Transformers Embeddings\nall-MiniLM-L6-v2, 384-dim]
        E --> F[(FAISS Vector Store\nLocal faiss_index.bin)]
        D --> G[(SQLite Database\nDocuments & Chunks Metadata)]
    end

    subgraph RETRIEVAL["🔍 RAG Query & Inference Pipeline"]
        H[User Asks Question] --> I[NLP Query Preprocessor]
        I --> J[Query Embedding Vector]
        J --> K[FAISS Vector Search\nExact Cosine Similarity]
        K --> L[Filter Chunks by Similarity Threshold]
        L --> M[Top-K Ranked Context Chunks]
        M --> N[Prompt Builder + Memory Window + Anti-Hallucination Guardrails]
        N --> O[Local LLM - Ollama\ne.g. Llama 3.2 / Mistral / Phi-3]
        O --> P[Streaming Answer + Source Citations]
    end

    F -.->|Vector Similarity| K
    G -.->|Metadata & Text| M
```

---

## 🔬 Machine Learning & NLP Components

| Component | Technology | Purpose |
| :--- | :--- | :--- |
| **Dense Vector Embeddings** | `sentence-transformers/all-MiniLM-L6-v2` | Maps text chunks into a 384-dimensional continuous semantic space. |
| **Vector Search Engine** | `FAISS (IndexFlatIP)` | Computes exact inner product similarity on normalized vectors (Cosine Similarity). |
| **Similarity Computation** | `scikit-learn` & `NumPy` | Computes pairwise cosine distance and validates retrieval relevance scores. |
| **Document Loaders** | `pypdf`, `python-docx`, `python-pptx`, `openpyxl`, `pandas` | Formats multi-format files into structured, page-tagged text blocks. |
| **Evaluation Metrics** | Precision@K, Recall@K, MRR | Measures information retrieval accuracy across test questions. |
| **Local LLM Engine** | Ollama (`llama3.2`, `mistral`, `phi3`, etc.) | Generates contextualized answers grounded strictly in retrieved chunks. |

---

## 📁 Project Structure

```
Rag Based personal AI Chatbot/
│
├── backend/
│   ├── main.py                     # FastAPI server, lifespan, CORS, and routers
│   ├── config.py                   # Pydantic settings loading .env and paths
│   ├── database.py                 # SQLite CRUD (documents, chunks, conversations, messages)
│   ├── requirements.txt            # Python dependencies
│   │
│   ├── api/
│   │   ├── health.py               # /api/health (System status & Ollama models)
│   │   ├── documents.py            # /api/documents (Upload, list, inspect chunks, delete)
│   │   ├── chat.py                 # /api/chat (SSE streaming & synchronous chat)
│   │   ├── conversations.py        # /api/conversations (Chat history threads)
│   │   ├── settings.py             # /api/settings (Hyperparameter configuration)
│   │   └── rag.py                  # /api/rag/debug & /api/rag/evaluate
│   │
│   ├── ml/
│   │   ├── embeddings.py           # Sentence-Transformers loader, caching & normalization
│   │   └── similarity.py           # Cosine similarity and IR metrics (P@K, R@K, MRR)
│   │
│   ├── rag/
│   │   ├── vector_store.py         # FAISS vector store with local persistence
│   │   ├── retriever.py            # Dense retrieval & threshold filtering
│   │   ├── prompt_builder.py       # Anti-hallucination prompt & history windowing
│   │   ├── query_processor.py      # Query cleaning and retrieval orchestration
│   │   └── pipeline.py             # End-to-end RAG coordinator with offline fallback
│   │
│   ├── document_processing/
│   │   ├── pdf_loader.py           # PyPDF extraction with page metadata
│   │   ├── docx_loader.py          # python-docx parser with heading/table support
│   │   ├── txt_loader.py           # Plain text reader with encoding fallbacks
│   │   ├── pptx_loader.py          # python-pptx slide and shape extractor
│   │   ├── xlsx_loader.py          # Excel spreadsheet structured extractor
│   │   ├── csv_loader.py           # CSV tabular row-batch extractor
│   │   └── chunker.py              # Semantic sliding-window chunker
│   │
│   ├── models/
│   │   └── schemas.py              # Pydantic schemas for request/response models
│   │
│   └── data/                       # Local persisted storage
│       ├── uploads/                # Saved source files
│       ├── vector_store/           # FAISS index (faiss_index.bin & metadata)
│       └── database/               # SQLite database (knowledge_base.db)
│
├── frontend/
│   ├── src/
│   │   ├── components/             # Sidebar, ChatArea, ChatInput, MessageItem, SourceCard
│   │   ├── pages/                  # DocumentsPage, SettingsPage, DebugPage, EvaluationPage
│   │   ├── context/                # AppContext & ThemeContext
│   │   ├── services/               # API client & SSE streaming reader
│   │   ├── App.jsx                 # Main layout & router
│   │   └── index.css               # Tailwind CSS & custom styling
│   ├── package.json                # Node dependencies
│   └── vite.config.js              # Vite bundler & API proxy
│
├── .env.example                    # Configuration template
├── start_app.bat                   # Master one-click Windows launcher
├── start_backend.bat               # Backend standalone launcher
├── start_frontend.bat              # Frontend standalone launcher
└── README.md                       # Complete documentation
```

---

## 🚀 Quickstart Guide

### Prerequisites
1. **Python 3.11+** (e.g., Python 3.13)
2. **Node.js LTS** (Node 20+)
3. **Ollama** (Recommended for local generative responses: [Download Ollama](https://ollama.com/))

### 1. One-Click Launch (Windows)
Simply double-click:
```cmd
start_app.bat
```
The script will automatically:
- Verify Python and Node.js environments.
- Create the Python virtual environment (`.venv`) and install dependencies.
- Install frontend npm packages.
- Start the FastAPI backend (`http://127.0.0.1:8000`).
- Start the React frontend (`http://localhost:5173`).
- Open your browser to the application interface.

---

### 2. Manual Installation & Execution

#### Step A: Setup Backend
```bash
# 1. Create virtual environment
python -m venv .venv

# 2. Activate virtual environment
# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate

# 3. Install Python dependencies
pip install -r backend/requirements.txt

# 4. Start FastAPI server
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

#### Step B: Setup Frontend
```bash
cd frontend

# 1. Install packages
npm install

# 2. Start Vite development server
npm run dev
```
Open **`http://localhost:5173`** in your browser.

---

### 3. Setting Up Local Ollama LLM (Optional but Recommended)

1. Download and install **Ollama** from [https://ollama.com](https://ollama.com).
2. Pull the lightweight default model:
   ```bash
   ollama pull llama3.2
   ```
3. Start the Ollama server (or leave it running in the background):
   ```bash
   ollama serve
   ```
> **Note:** If Ollama is not installed or running, Personal AI will gracefully switch to **Extractive Fallback Mode**, presenting the exact retrieved document excerpts with source references without crashing.

---

## 📡 REST API Documentation

FastAPI provides an interactive OpenAPI / Swagger UI at:
👉 **`http://127.0.0.1:8000/docs`**

### Key Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | System status, vector counts, embedding device, Ollama connection. |
| `POST` | `/api/documents/upload` | Upload & ingest documents (PDF, DOCX, TXT, PPTX, XLSX, CSV). |
| `GET` | `/api/documents` | List all ingested documents and metadata. |
| `GET` | `/api/documents/{id}/chunks` | Inspect all semantic chunks of a specific document. |
| `DELETE`| `/api/documents/{id}` | Remove document from SQLite, FAISS vectors, and disk. |
| `POST` | `/api/chat` | Main chat endpoint supporting real-time SSE streaming. |
| `GET` | `/api/conversations` | List conversation threads. |
| `GET` | `/api/conversations/{id}` | Get full conversation history. |
| `GET` | `/api/settings` | Read current system hyperparameters and available models. |
| `POST` | `/api/settings` | Update runtime settings (`top_k`, `threshold`, `chunk_size`, etc.). |
| `POST` | `/api/rag/debug` | Trace step-by-step query embedding, FAISS scores, and prompt construction. |
| `POST` | `/api/rag/evaluate` | Benchmark test queries and calculate Precision@K, Recall@K, and MRR. |

---

## 🎓 College Viva / Project Presentation Q&A

### 1. What is RAG and why is it better than a standard LLM?
Standard LLMs hallucinate and lack access to private, proprietary, or recently created documents. **Retrieval-Augmented Generation (RAG)** grounds the model by searching a vector database for exact factual excerpts matching the user's query and injecting them directly into the context window with strict anti-hallucination instructions.

### 2. How does FAISS work in this project?
FAISS (**Facebook AI Similarity Search**) builds an in-memory index (`IndexFlatIP`). Document chunks and queries are embedded as 384-dimensional unit vectors (L2-normalized). In this normalized space, the inner product is mathematically identical to **Cosine Similarity**:
$$\text{Cosine Similarity}(\mathbf{u}, \mathbf{v}) = \frac{\mathbf{u} \cdot \mathbf{v}}{\|\mathbf{u}\|_2 \|\mathbf{v}\|_2} = \mathbf{u}_{\text{norm}} \cdot \mathbf{v}_{\text{norm}}$$

### 3. Why is chunk overlap necessary?
Semantic ideas often cross sentence or paragraph boundaries. A **chunk overlap** (e.g. 120 words) ensures that critical contextual information is not lost at the boundary between two adjacent chunks.

### 4. How are Precision@K, Recall@K, and MRR calculated?
- **Precision@K**: Proportion of the top-$K$ retrieved chunks that contain ground-truth relevant content.
- **Recall@K**: Proportion of all relevant ground-truth items successfully captured in the top-$K$.
- **Mean Reciprocal Rank (MRR)**: Average of the reciprocal rank of the first relevant document across test queries:
  $$\text{MRR} = \frac{1}{|Q|} \sum_{i=1}^{|Q|} \frac{1}{\text{rank}_i}$$

---

## 🛠️ Troubleshooting

- **Ollama connection error**: Ensure `ollama serve` is running and accessible at `http://localhost:11434`.
- **Model not found in Ollama**: Run `ollama pull llama3.2` or change the model tag in the Settings page.
- **CORS issues**: FastAPI is configured to allow all origins (`*`) for local development.
- **Missing packages**: Run `pip install -r backend/requirements.txt` inside your `.venv`.

---

## 📜 License
This project is open-source and created for personal and educational use.
