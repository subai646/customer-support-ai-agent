from pathlib import Path

# Repository root and shared folders
ROOT_DIR = Path(__file__).resolve().parent.parent
SHARED_DIR = ROOT_DIR / "shared"
RAG_DIR = SHARED_DIR / "rag"
DATA_DIR = SHARED_DIR / "data"

DOCS_DIR = RAG_DIR / "knowledge_base" / "docs"
WEB_DIR = RAG_DIR / "knowledge_base" / "web"
VECTOR_STORE_DIR = RAG_DIR / "vector_store"

# Fake back-office data used by the tools
ORDERS_FILE = DATA_DIR / "fake_orders.json"
PLANS_FILE = DATA_DIR / "fake_plans.json"

# Embedding model (free, runs locally — no API key needed)
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

# Single ChromaDB collection for all content
CHROMA_COLLECTION = "wayhop_kb"

# Claude model used for all agents
CLAUDE_MODEL = "claude-sonnet-4-6"

# How documents are split into chunks
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50

# Maps each document filename to an agent category.
# faq    → UC-INF-01 (FAQ Agent)
# travel → UC-INF-02 (Travel Agent)
# policy → UC-INF-03 (Policy Agent)
DOC_CATEGORIES = {
    "01-company-and-plans.pdf": "policy",
    "02-esim-install-and-troubleshooting.docx": "faq",
    "03-refund-and-cancellation-policy.pdf": "policy",
    "04-faq-and-coverage.docx": "travel",
    "05-device-compatibility.pdf": "faq",
}

