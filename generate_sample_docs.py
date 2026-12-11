"""
Helper script to generate clean sample documents for testing Personal AI RAG Assistant.
Generates: TXT, CSV, DOCX, XLSX, PPTX.
"""
from pathlib import Path
import csv
import pandas as pd
import docx
import pptx

SAMPLE_DIR = Path(__file__).resolve().parent / "sample_docs"
SAMPLE_DIR.mkdir(parents=True, exist_ok=True)

# 1. Generate TXT
txt_content = """# Deep Learning and Natural Language Processing Overview

Natural Language Processing (NLP) is a subfield of artificial intelligence focused on enabling computers to understand, interpret, and generate human language.

## Key Architectures
1. Transformer Architecture: Introduced in the landmark 2017 paper 'Attention Is All You Need', transformers rely entirely on self-attention mechanisms to compute representations of input and output without using sequence-aligned RNNs or convolution.
2. BERT (Bidirectional Encoder Representations from Transformers): Designed to pre-train deep bidirectional representations from unlabeled text by jointly conditioning on both left and right context.
3. Sentence-Transformers (SBERT): A modification of the pretrained BERT network that uses siamese and triplet network structures to derive semantically meaningful sentence embeddings that can be compared using cosine similarity.

## Vector Search with FAISS
Facebook AI Similarity Search (FAISS) is a library for efficient similarity search and clustering of dense vectors. It contains algorithms that search in sets of vectors of any size, up to ones that do not fit in RAM. In normalized vector spaces, the inner product (IndexFlatIP) calculates exact Cosine Similarity.
"""

with open(SAMPLE_DIR / "nlp_deep_learning_notes.txt", "w", encoding="utf-8") as f:
    f.write(txt_content)

# 2. Generate CSV
csv_path = SAMPLE_DIR / "ml_algorithms_benchmark.csv"
csv_rows = [
    ["Algorithm", "Category", "Use_Case", "Time_Complexity", "Primary_Metric"],
    ["FAISS IndexFlatIP", "Vector Search", "Dense Semantic Retrieval", "O(d * N)", "Cosine Similarity"],
    ["Sentence-BERT (MiniLM)", "NLP Embeddings", "Text Vectorization (384-dim)", "O(L^2)", "Semantic Similarity"],
    ["Random Forest", "Supervised Ensemble", "Tabular Classification", "O(M * N * log N)", "F1 Score / AUC"],
    ["Gradient Boosting (XGBoost)", "Boosting Ensemble", "High Precision Tabular", "O(K * d * N)", "Log Loss / RMSE"],
    ["K-Means Clustering", "Unsupervised", "Customer Segmentation", "O(K * N * d * I)", "Silhouette Score"],
    ["Support Vector Machine", "Supervised", "High-dimensional classification", "O(N^2 to N^3)", "Accuracy"]
]
with open(csv_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerows(csv_rows)

# 3. Generate DOCX
doc = docx.Document()
doc.add_heading("Production RAG Architecture Specification", level=0)
doc.add_paragraph("This technical specification outlines the design of our local-first Retrieval-Augmented Generation system.")

doc.add_heading("1. Document Ingestion Pipeline", level=1)
doc.add_paragraph(
    "The document ingestion pipeline processes incoming files through three modular stages: "
    "First, multi-format text extraction extracts textual contents and metadata from PDF, DOCX, TXT, PPTX, and CSV files. "
    "Second, the Intelligent Chunker breaks text into semantic sections using paragraph boundaries and sliding window overlap. "
    "Third, the Sentence-Transformers model encodes chunks into 384-dimensional unit vectors."
)

doc.add_heading("2. Retrieval and Hallucination Prevention", level=1)
doc.add_paragraph(
    "During query time, user questions are embedded and matched against the FAISS vector index using exact cosine similarity. "
    "A similarity threshold filters out irrelevant documents. The system prompt instructs the local LLM to ground answers "
    "strictly in the retrieved context and declare when information is insufficient."
)

t = doc.add_table(rows=1, cols=3)
hdr_cells = t.rows[0].cells
hdr_cells[0].text = "Stage"
hdr_cells[1].text = "Technology"
hdr_cells[2].text = "Latency"
r1 = t.add_row().cells
r1[0].text = "Embedding Generation"
r1[1].text = "all-MiniLM-L6-v2"
r1[2].text = "< 25 ms"
r2 = t.add_row().cells
r2[0].text = "Vector Similarity"
r2[1].text = "FAISS (IndexFlatIP)"
r2[2].text = "< 5 ms"

doc.save(str(SAMPLE_DIR / "system_architecture_spec.docx"))

# 4. Generate XLSX
df = pd.DataFrame({
    "Project_Milestone": ["Requirements & Design", "Document Ingestion", "FAISS Vector DB", "Local LLM Integration", "React UI & Debugger"],
    "Status": ["Completed", "Completed", "Completed", "Completed", "Completed"],
    "Confidence": [1.0, 1.0, 1.0, 1.0, 1.0],
    "Module": ["config/models", "document_processing", "rag/vector_store", "rag/pipeline", "frontend/src"]
})
df.to_excel(str(SAMPLE_DIR / "project_milestones.xlsx"), index=False)

# 5. Generate PPTX
prs = pptx.Presentation()
slide_layout = prs.slide_layouts[0] # Title slide
slide = prs.slides.add_slide(slide_layout)
slide.shapes.title.text = "Personal AI: RAG System Architecture"
slide.placeholders[1].text = "College Project Presentation\nMachine Learning & NLP with FAISS"

slide_layout2 = prs.slide_layouts[1] # Title and content
slide2 = prs.slides.add_slide(slide_layout2)
slide2.shapes.title.text = "Key Innovation & Methodology"
body_shape = slide2.shapes.placeholders[1]
tf = body_shape.text_frame
tf.text = "1. Dense semantic retrieval with 384-dimensional MiniLM embeddings"
p = tf.add_paragraph()
p.text = "2. Exact Cosine Similarity search with FAISS IndexFlatIP"
p2 = tf.add_paragraph()
p2.text = "3. Zero cloud API dependencies running on standard laptop hardware"

prs.save(str(SAMPLE_DIR / "ai_project_presentation.pptx"))

print(f"Successfully generated sample documents in {SAMPLE_DIR}")
