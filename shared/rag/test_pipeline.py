"""
test_pipeline.py
Runs 8 test questions through the full RAG pipeline and shows:
  - The question
  - Which KB documents were retrieved (sources)
  - The agent's answer

Usage (from the repository root):
    python -m shared.rag.test_pipeline
"""

import sys
import os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from dotenv import load_dotenv
from shared.config import ROOT_DIR
load_dotenv(ROOT_DIR / ".env")

from langchain_core.messages import HumanMessage
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from shared.graph.graph import build_graph
from shared.config import VECTOR_STORE_DIR, EMBEDDING_MODEL, CHROMA_COLLECTION

QUESTIONS = [
    # Refunds
    "What is your refund policy?",
    # eSIM install
    "How do I install my eSIM on an iPhone?",
    # Plans
    "What data plans do you offer for Europe?",
    # Device compatibility
    "Is the Samsung Galaxy S22 compatible with eSIM?",
    # Plans – usage
    "What happens to my data balance when the plan expires?",
    # eSIM troubleshooting
    "My eSIM is installed but I have no internet, what should I do?",
    # Device compatibility – edge case
    "Will an eSIM work on a carrier-locked phone?",
    # Off-topic
    "What is the best restaurant in Tokyo?",
]


def get_sources(question: str, vectorstore: Chroma) -> list[str]:
    """Return the top-3 source documents retrieved for a question."""
    docs = vectorstore.similarity_search(question, k=3)
    seen = []
    for doc in docs:
        source = doc.metadata.get("source_file", "unknown")
        category = doc.metadata.get("category", "unknown")
        label = f"{source}  [{category}]"
        if label not in seen:
            seen.append(label)
    return seen


def run():
    print("Loading embedding model and vector store...")
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    vectorstore = Chroma(
        collection_name=CHROMA_COLLECTION,
        embedding_function=embeddings,
        persist_directory=str(VECTOR_STORE_DIR),
    )

    print("Building agent graph...")
    app = build_graph()

    print("\n" + "=" * 65)
    print("  Wayhop RAG Pipeline — Test Run")
    print("=" * 65)

    for i, question in enumerate(QUESTIONS, 1):
        print(f"\nQ{i}: {question}")
        print("-" * 65)

        # Sources retrieved from ChromaDB
        sources = get_sources(question, vectorstore)
        print("Sources used:")
        for s in sources:
            print(f"  • {s}")

        # Full answer from the graph
        result = app.invoke({"messages": [HumanMessage(content=question)]})
        answer = result["messages"][-1].content
        print(f"\nAnswer:\n{answer}")
        print("=" * 65)


if __name__ == "__main__":
    run()
